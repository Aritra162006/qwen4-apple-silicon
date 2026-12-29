"""Paired T1 greedy verification. Never execute generated code."""

import fcntl
import hashlib
import json
import shutil
import signal
import sys
import time

from metal_lab import MetalRequest, d
from runtime import stats


def check():
    pack = d / "dflash2-q4_0-sel4.pack"
    with pack.open("rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != "5998c27230a728413d0011a3f9522ea9f856b1ccd8d7f078c4a3335b62ff008b"
        ):
            raise ValueError("DFlash draft digest mismatch")
    swap = stats()[1]
    cases = [
        (
            "Return only a JSON array of the integers 1 to 20 inclusive, in order.",
            list(range(1, 21)),
        ),
        (
            "Return only compact JSON with keys fps, frames, seconds, times in this order. A 30 fps clip lasts 3 seconds. times is the list of whole second boundaries including both endpoints.",
            dict(fps=30, frames=90, seconds=3, times=[0, 1, 2, 3]),
        ),
    ]
    outputs = {}
    for profile in (
        ["draft"] if sys.argv[1:] == ["--draft-only"] else ["stock", "draft"]
    ):
        if stats()[0] != 1 or stats()[1] - swap > 384:
            raise SystemExit("Resource gate")
        start = time.monotonic()
        engine = MetalRequest(False, 1, profile=profile)
        startup = round(time.monotonic() - start, 3)
        try:
            for i, (question, expected) in enumerate(cases):
                r = engine.run(question, 1, 96)
                content = r.pop("answer")
                try:
                    value = json.loads(content)
                    ok = value == expected and (i == 0 or list(value) == list(expected))
                except ValueError:
                    ok = False
                if profile == "stock":
                    outputs[i] = content
                r.update(
                    profile=profile,
                    case=i,
                    exact_json=ok,
                    same_text=outputs[i] == content if i in outputs else None,
                    startup=startup if i == 0 else 0,
                )
                print(json.dumps(r), flush=True)
        finally:
            engine.close()
            shutil.copy("logs/metal-engine", "logs/df2-" + profile)


if __name__ == "__main__":
    locks = [open("data/" + key + ".lock", "a") for key in ("runtime", "agent")]
    for lock in locks:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    check()
