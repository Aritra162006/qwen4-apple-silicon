"""Real compaction and cold process recovery in a generated Harness project."""

import json
import os
import secrets
import signal
import subprocess as sp
import sys
import time
from pathlib import Path

from compression import zstd

from agent import command
from runtime import alive, health, stats


def main():
    if alive() or health():
        raise SystemExit("Stop existing inference first")
    name = "history-" + secrets.token_hex(5)
    marker = "CUE" + str(10000 + secrets.randbelow(90000))
    root = Path("logs", name)
    root.mkdir(mode=0o700)
    print(root, flush=True)
    state = Path("data/checks", name, "state-src")
    env = dict(
        os.environ,
        LOCAL_CHECK="1",
        LOCAL_HISTORY_CHECK="1",
        LOCAL_OFFLINE="1",
        LOCAL_CONTEXT="8192",
        LOCAL_TOOLS="edit",
        LOCAL_PREFIX="1",
        LOCAL_TRACE="1",
        LOCAL_BUDGET="1",
        LOCAL_PRESERVE="0",
        MODE="T1",
    )
    sp.run(
        ["./mac", "init", name, "fixtures/sample"],
        env=env,
        check=True,
        timeout=60,
        stdout=sp.DEVNULL,
    )
    config = Path("local.yml").read_text()
    assert "thresholdRatio: 0.75" in config
    Path("work/history-check.yml").write_text(
        config.replace("thresholdRatio: 0.75", "thresholdRatio: 0.5")
        .replace("contextWindow: 16384", "contextWindow: 8192")
        .replace("quoteTokens: 1536", "quoteTokens: 192")
    )
    initial = stats()[1]

    def turn(action, text, tag):
        if stats()[0] != 1 or stats()[1] - initial > 384:
            raise SystemExit("Resource gate")
        t = time.monotonic()
        with (root / tag).open("w") as log:
            proc = sp.Popen(
                ["./mac", action, name, text], env=env, stdout=log, stderr=sp.STDOUT
            )
            try:
                proc.wait(1800)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(20)
        print(tag, proc.returncode, round(time.monotonic() - t, 2), flush=True)
        if proc.returncode:
            raise RuntimeError("Incomplete " + tag)
        return (root / tag).read_text()

    def summary():
        archive = next((state / "dsh/sessions").glob("*/*/session.v4.jsonl.zstd"))
        with zstd.open(archive, "rt") as f:
            return [
                d["data"]["summary"]
                for d in map(json.loads, f)
                if d["type"] == "compaction/summary"
            ]

    def stop(tag):
        sp.run(["./mac", "stop"], check=True)
        (root / tag).write_bytes(Path("logs/history-server").read_bytes())

    sp.run(["./mac", "start", "history"], env=env, check=True)
    try:
        turn(
            "ask",
            "Required project identifier "
            + marker
            + ". Keep this exact identifier in any handoff. Pending implementation: add a function framesAt(seconds) to clock.ts returning Math.round(seconds * RATE). Do not edit yet. Ignore synthetic filler:"
            + " blue" * 2200
            + "\nEnd filler. Do not use tools. Reply only READY.",
            "initial",
        )
        session = (state / "session").read_text()
    finally:
        stop("initial-engine")
    sp.run(["./mac", "start", "history"], env=env, check=True)
    try:
        reply = turn(
            "resume",
            "Pause implementation. From the handoff summary, reply with only the exact project identifier beginning with CUE. Do not use tools.",
            "recall",
        )
        wd = (state.parent / "src").resolve()
        assert sorted(x.name for x in wd.iterdir()) == ["clock.ts", "main.ts"]
        assert all(
            (wd / x.name).read_bytes() == x.read_bytes()
            for x in Path("fixtures/sample").glob("*.ts")
        )
        summaries = summary()
        info = dict(
            summaries=len(summaries),
            retained=any(marker in str(s) for s in summaries),
            recalled=marker in reply,
            same_session=session == (state / "session").read_text(),
            swap_delta=stats()[1] - initial,
        )
        print(json.dumps(info), flush=True)
        assert info["recalled"] and info["same_session"] and info["retained"]
        env["LOCAL_HISTORY_CHECK"] = "0"
        turn(
            "resume",
            "Now implement the pending framesAt function from the handoff. Use read and edit on clock.ts. Export the TypeScript function with a number parameter. Keep existing code unchanged. After editing reply DONE.",
            "implementation",
        )
        wd = (state.parent / "src").resolve()
        result = command(
            """node --input-type=module -e 'import {framesAt, ticks, RATE} from "./clock.ts";import {elapsed} from "./main.ts";if(RATE!==24||elapsed(1)!==1||![0,1,0.04,2.6].every(s=>framesAt(s)===Math.round(s*24)&&ticks(s)===framesAt(s)))throw Error()'""",
            wd,
        )
        ok = (
            result.startswith("exit 0\n")
            and (wd / "main.ts").read_bytes()
            == Path("fixtures/sample/main.ts").read_bytes()
            and (state / "session").read_text() == session
        )
        print("implementation verified", ok, flush=True)
        assert ok
        info.update(implementation=ok, swap_delta=stats()[1] - initial)
        (root / "summary.json").write_text(json.dumps(info))
    finally:
        stop("resume-engine")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    main()
