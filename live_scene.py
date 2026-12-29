"""Use the real coding harness to repair a measured, synthetic animation defect."""

import fcntl
import json
import os
import re
import secrets
import signal
import subprocess as sp
import sys
import time
from pathlib import Path

from runtime import alive, health
from sync_check import render
from visual import compare


def main():
    if alive() or health():
        raise SystemExit("Stop existing inference first")
    key = "scene-" + secrets.token_hex(5)
    env = dict(
        os.environ,
        LOCAL_CHECK="1",
        LOCAL_TOOLS="edit",
        LOCAL_TRACE="1",
        LOCAL_BUDGET="1",
        LOCAL_PRESERVE="0",
        LOCAL_PREFIX="1",
        MODE="T1",
    )
    source = Path("fixtures/bounce")
    template = (source / "motion.mjs").read_text()
    directory = Path("logs", key)
    directory.mkdir(mode=0o700)
    print(directory, flush=True)
    wd = Path("data/checks", key, "src").resolve()
    sp.run(
        ["./mac", "init", key, source],
        env=env,
        check=True,
        stdout=sp.DEVNULL,
        timeout=60,
    )

    def capture(label):
        with open("data/agent.lock", "a") as a, open("data/runtime.lock", "a") as b:
            for f in (a, b):
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return render(wd, directory / (label + ".mp4"))

    before = capture("before")
    assert before["lag"] > 0.10
    prompt = f"""Fix the sound timing bug in motion.mjs. In a 30 fps render, the ball hits the floor at zero-based frame {before["impact_frame"]}, but the audible onset is at {before["onset"]} seconds. Read motion.mjs then edit only the numeric literal assigned to cueSeconds to align the sound with impact. Preserve all other bytes. Reply DONE after the edit. I'll render and verify."""
    sp.run(["./mac", "fast"], check=True, timeout=210)
    try:
        start = time.monotonic()
        with (directory / "harness").open("w") as log:
            p = sp.Popen(
                ["./mac", "ask", key, prompt], env=env, stdout=log, stderr=sp.STDOUT
            )
            try:
                p.wait(900)
            finally:
                if p.poll() is None:
                    p.terminate()
                    p.wait(20)
        elapsed = round(time.monotonic() - start, 2)
        if p.returncode:
            raise SystemExit("Incomplete Harness turn")
    finally:
        sp.run(["./mac", "stop"], check=True)
    # Re-render only after checking that the only change is one decimal literal.
    revised = (wd / "motion.mjs").read_text()
    match = re.fullmatch(
        re.escape(template).replace(re.escape("1.18"), r"([0-9]+(?:\.[0-9]+)?)"),
        revised,
    )
    if (
        not match
        or not 0 <= float(match[1]) < 1.9
        or sorted(x.name for x in wd.iterdir()) != ["motion.mjs", "render.mjs"]
        or (wd / "render.mjs").read_bytes() != (source / "render.mjs").read_bytes()
    ):
        raise RuntimeError("Unexpected edit. Render skipped.")
    after = capture("after")
    report = compare(
        directory / "before.mp4", directory / "after.mp4", directory / "review"
    )
    result = dict(
        before=before,
        after=after,
        seconds=elapsed,
        cue=match[1],
        rgb=report["max_rgb_error"],
    )
    (directory / "summary.json").write_text(json.dumps(result))
    print(result)
    assert (
        abs(after["lag"]) <= 0.01
        and after["impact_frame"] == before["impact_frame"]
        and result["rgb"] == 0
    )
    assert template == (source / "motion.mjs").read_text()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    main()
