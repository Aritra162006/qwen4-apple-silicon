"""Measure actual usage with a distinct workload per tier; stop on safety gate."""

import os
import shutil
import subprocess as sp
import sys
import time

from runtime import alive, health, stats

if alive() or health():
    raise SystemExit("Stop existing server before ladder")
start = stats()[1]
for n in [int(s) for s in sys.argv[1:]] or (16384, 32768, 65536, 131072):
    assert n in (16384, 32768, 65536, 131072)
    level, swap = stats()
    if level != 1 or swap - start > 384:
        raise SystemExit("Resource gate")
    env = {**os.environ, "LOCAL_CONTEXT": str(n + 1024)}
    if n >= 65536:
        env.setdefault("LOCAL_KV", "disk")
    print(
        "target",
        n,
        "configured",
        n + 1024,
        "KV",
        env.get("LOCAL_KV", "default"),
        flush=True,
    )
    try:
        sp.run(["./mac", "start"], env=env, check=True)
        sp.run([sys.executable, "live.py", str(n)], env=env, check=True)
    finally:
        sp.run(["./mac", "stop"], check=True)
        shutil.copy("logs/runtime", "logs/context-" + str(n))
    time.sleep(3)
