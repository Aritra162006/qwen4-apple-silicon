"""Network-denied isolated probes on generated data for the pinned Metal engine."""

import fcntl
import json
import re
import shutil
import signal
import sys
import time
from pathlib import Path

from metal_lab import MetalRequest
from runtime import stats


def run(profile, test):
    t = time.monotonic()
    engine = MetalRequest(True, 3, profile=profile)
    startup = round(time.monotonic() - t, 3)
    log = Path("logs/metal-engine")
    try:
        header = log.read_text()
        assert "T=3 core=[12,28)" in header
        assert ("Phase-Adaptive Depth ON" in header) == (profile == "phase")
        assert ("tail_T3=32" in header) == (profile == "tail")
        prompts = (
            [(3, "Return only the sum of 23 and 19.", "42")]
            if test == "thinking"
            else [
                (
                    3,
                    "Ignore filler:" + " blue" * 170 + "\nReturn only the number 74.",
                    "74",
                )
            ]
        )
        if test == "reuse":
            prompts = [
                (
                    k,
                    "Ignore filler:"
                    + " blue" * 170
                    + "\nReturn only the number "
                    + n
                    + ".",
                    n,
                )
                for k, n in [(3, "74"), (3, "65"), (1, "52"), (3, "74")]
            ]
        for i, (tier, text, expected) in enumerate(prompts):
            offset = log.stat().st_size
            r = engine.run(
                text, tier, 128 if test == "thinking" else 12, think=test == "thinking"
            )
            for attempt in range(20):
                m = re.search(
                    r"prompt \d+ tokens = (\d+) reused", log.read_text()[offset:]
                )
                if m:
                    break
                time.sleep(0.05)
            reused = int(m[1]) if m else None
            r.update(
                test=test,
                profile=profile,
                step=i,
                ok=r.pop("answer") == expected,
                startup=startup if i == 0 else 0,
                reused=reused,
            )
            r.pop("engine")
            print(json.dumps(r), flush=True)
            if i != 1 and reused != 0:
                raise RuntimeError("Unexpected cross-mode cache hit or missing log")
    finally:
        engine.close()
        shutil.copy(log, "logs/depth-" + test + "-" + profile)


if __name__ == "__main__":
    locks = [open("data/" + key + ".lock", "a") for key in ("runtime", "agent")]
    for lock in locks:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    start = stats()[1]
    for test, profiles in [
        ("thinking", ["stock", "phase"]),
        ("prefill", ["stock", "tail"]),
        ("reuse", ["cache"]),
    ]:
        if len(sys.argv) > 1 and test not in sys.argv[1:]:
            continue
        for profile in profiles:
            if stats()[0] != 1 or stats()[1] - start > 384:
                raise SystemExit("Resource gate")
            run(profile, test)
