"""Strict two-file synthetic edit and runtime checks on the supervised server."""

import json
import os
import secrets
import subprocess as sp
import time
from pathlib import Path

from agent import command
from runtime import alive, health, stats

if not alive() or not health() or stats()[0] != 1:
    raise SystemExit("Start a supervised profile in normal pressure first")
name = "refactor-" + secrets.token_hex(4)
env = dict(
    os.environ,
    LOCAL_CHECK="1",
    LOCAL_TRACE="1",
    LOCAL_PREFIX="1",
    LOCAL_TOOLS="edit",
    LOCAL_PRESERVE="0",
    LOCAL_BUDGET="1",
    MODE="T1",
)
source = Path("fixtures/sample")
wd = Path("data/checks", name, "src").resolve()
log = Path("logs", name)
sp.run(
    ["./mac", "init", name, source], env=env, check=True, timeout=60, stdout=sp.DEVNULL
)
task = (
    "Rename the exported constant RATE to FPS in clock.ts and all its uses in clock.ts and main.ts. "
    "Use read once per file then edit once per file with replace_all=true. Keep the value, behavior and all other bytes unchanged. "
    "Only these two files. Reply DONE after both edits. I will run tests."
)
start = time.monotonic()
swap = stats()[1]
with log.open("w") as f:
    p = sp.Popen(["./mac", "ask", name, task], env=env, stdout=f, stderr=sp.STDOUT)
    try:
        p.wait(900)
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(18)
elapsed = time.monotonic() - start
rows = [json.loads(x) for x in log.read_text().splitlines() if x.startswith('{"step":')]
exact = sorted(x.name for x in wd.iterdir()) == ["clock.ts", "main.ts"] and all(
    (wd / x.name).read_bytes() == x.read_bytes().replace(b"RATE", b"FPS")
    for x in source.glob("*.ts")
)
check = command(
    """node --input-type=module -e 'import {ticks,FPS} from "./clock.ts";import {elapsed,label} from "./main.ts";if(FPS!==24||ticks(2)!==48||label(1)!=="24"||elapsed(2)!==2)throw Error()'""",
    wd,
)
result = dict(
    log=str(log),
    exit=p.returncode,
    exact=exact,
    tests=check.startswith("exit 0\n"),
    steps=len(rows),
    results=rows[-1]["tool_results"] if rows else 0,
    seconds=round(elapsed, 2),
    swap_delta=stats()[1] - swap,
)
print(json.dumps(result), flush=True)
assert p.returncode == 0 and exact and result["tests"] and result["results"] == 4
