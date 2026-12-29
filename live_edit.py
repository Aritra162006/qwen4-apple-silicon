"""Live multi-turn DeepSeek Harness test. Only a generated test copy can be changed."""

import json
import os
import secrets
import subprocess as sp
import time
from pathlib import Path

from agent import command
from runtime import alive, health, stats

assert alive() and health() and stats()[0] == 1
name = "edit-" + secrets.token_hex(4)
env = dict(
    os.environ,
    LOCAL_CHECK="1",
    LOCAL_TRACE="1",
    LOCAL_PREFIX="1",
    LOCAL_TOOLS="edit",
    LOCAL_PRESERVE="0",
    MODE="T1",
)
sp.run(["./mac", "init", name, "fixtures/sample"], env=env, check=True, timeout=60)
wd = Path("data/checks", name, "src").resolve()
source = Path("fixtures/sample/clock.ts").read_text()
assert (wd / "clock.ts").read_text() == source
start = time.monotonic()
swap = stats()[1]
with open("logs/edit-run", "w") as out:
    p = sp.Popen(
        [
            "./mac",
            "ask",
            name,
            "Use read on clock.ts, then use edit to change the RATE constant from 24 to 30. Keep everything else unchanged. After the successful edit reply only DONE. I will run the tests.",
        ],
        env=env,
        stdout=out,
        stderr=sp.STDOUT,
    )
    try:
        p.wait(1500)
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(18)
elapsed = time.monotonic() - start
rows = [
    json.loads(l)
    for l in Path("logs/edit-run").read_text().splitlines()
    if l.startswith('{"step":')
]
checks = command(
    """node --input-type=module -e 'import {ticks,RATE} from "./clock.ts";import {elapsed,label} from "./main.ts";if(RATE!==30||ticks(2)!==60||label(1)!=="30"||elapsed(2)!==2)throw Error()'""",
    wd,
)
ok = (
    (wd / "clock.ts").read_text() == source.replace("RATE = 24", "RATE = 30")
    and (wd / "main.ts").read_bytes() == Path("fixtures/sample/main.ts").read_bytes()
    and sorted(f.name for f in wd.iterdir()) == ["clock.ts", "main.ts"]
)
print(
    json.dumps(
        dict(
            exit=p.returncode,
            steps=len(rows),
            tool_results=rows[-1]["tool_results"] if rows else 0,
            exact=ok,
            tests=checks.startswith("exit 0\n"),
            seconds=round(elapsed, 3),
            swap_delta=stats()[1] - swap,
        )
    ),
    flush=True,
)
assert (
    p.returncode == 0
    and ok
    and checks.startswith("exit 0\n")
    and rows[-1]["tool_results"] >= 2
)
