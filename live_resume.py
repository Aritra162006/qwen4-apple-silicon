"""Live interruption and same-session recall using a generated identifier."""

import os
import secrets
import signal
import subprocess as sp
import time
from pathlib import Path

from runtime import alive, health

assert alive() and health()
env = {**os.environ, "LOCAL_CHECK": "1"}
name = "interrupt-" + secrets.token_hex(4)
marker = "RIVER" + str(10000 + secrets.randbelow(90000))
sp.run(["./mac", "init", name, "fixtures/sample"], env=env, check=True, timeout=45)
checkpoint = Path("data/checks") / name / "state-src/session"
log = Path("logs/runtime")
offset = log.stat().st_size
with open("logs/cancelled", "w") as out:
    p = sp.Popen(
        [
            "./mac",
            "ask",
            name,
            "Remember reference "
            + marker
            + ". Do not use tools. Write a long explanation of array sorting.",
        ],
        env=env,
        stdout=out,
        stderr=sp.STDOUT,
        start_new_session=True,
    )
    try:
        for _ in range(240):
            if checkpoint.exists() and b"launch_slot_" in log.read_bytes()[offset:]:
                break
            if p.poll() is not None:
                raise RuntimeError("Early exit")
            time.sleep(0.25)
        else:
            raise RuntimeError("No active inference")
        old = checkpoint.read_text()
        time.sleep(1)
        t = time.monotonic()
        p.send_signal(signal.SIGINT)
        assert p.wait(15) != 0
        print("Cancellation seconds", round(time.monotonic() - t, 3), flush=True)
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(15)
assert "flush on a closed handle" not in Path("logs/cancelled").read_text()
t = time.monotonic()
r = sp.run(
    [
        "./mac",
        "resume",
        name,
        "Stop the previous task. Return only the exact reference identifier in my previous message. Do not use any tools.",
    ],
    env=env,
    timeout=1250,
    text=True,
    capture_output=True,
)
print(
    "Restart seconds",
    round(time.monotonic() - t, 3),
    "same session",
    checkpoint.read_text() == old,
    "recall",
    marker in r.stdout,
    "exit",
    r.returncode,
    flush=True,
)
Path("logs/resumed").write_text(r.stdout + r.stderr)
assert checkpoint.read_text() == old and marker in r.stdout and r.returncode == 0
