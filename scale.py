"""Synthetic retrieval benchmark. No model, original files or user projects."""

import fcntl
import json
import os
import resource
import statistics
import subprocess
import time
from pathlib import Path

from bench import index
from retrieval import candidates, refresh

lock = open("data/agent.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
base = Path("data/checks/scale").resolve()
wd = base / "src"
wd.mkdir(exist_ok=True, parents=True)
os.environ["CBM_CACHE_DIR"] = str(base / "state-src/graph")


def ok():
    pressure, swap = subprocess.check_output(
        ["sysctl", "-n", "kern.memorystatus_vm_pressure_level", "vm.swapusage"],
        text=True,
    ).splitlines()
    if int(pressure) != 1:
        raise RuntimeError("Pressure elevated")
    return float(swap.split("used =")[1].split("M")[0])


start = ok()
for i in range(250):
    module = wd / f"feature{i:03d}"
    module.mkdir(exist_ok=True)
    (module / f"cost{i}.ts").write_text(
        "".join(
            f"export function cost{i}Item{j}(units: number) {{ return units * {j + 1}; }}\n"
            for j in range(12)
        )
    )
    (module / f"cost{i}.test.ts").write_text(
        f'import {{cost{i}Item3}} from "./cost{i}.ts";\nexport function verify{i}() {{return cost{i}Item3(10) === 40;}}\n'
    )
t = time.monotonic()
pr = refresh(wd, True)
cold = time.monotonic() - t
ok()
times = []
found = tests = 0
for i in (1, 12, 55, 103, 249):
    t = time.monotonic()
    s = candidates(f"find cost{i}Item3", wd, pr)
    times.append(time.monotonic() - t)
    found += f"cost{i}.ts 4-4" in s
    tests += f"cost{i}.test.ts" in s
p = wd / "feature249/cost249.ts"
with p.open("a") as f:
    f.write("export function newCostMarker(){return 1;}\n")
t = time.monotonic()
index(wd)
delta = time.monotonic() - t
assert "cost249.ts" in candidates("newCostMarker", wd, pr)
r = dict(
    source_files=500,
    planned_symbols=3250,
    cold_s=round(cold, 3),
    incremental_s=round(delta, 3),
    symbols=found,
    related_tests=tests,
    queries=5,
    median_ms=round(statistics.median(times) * 1000),
    child_peak_rss_mib=round(
        resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 2**20, 1
    ),
    swap_delta_mib=round(ok() - start, 1),
)
print(json.dumps(r))
assert found == tests == 5
