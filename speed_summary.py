"""Aggregate decode after first token. Include failed trials in the report."""

import json
import statistics
from pathlib import Path

for folder in sorted(Path("logs").glob("speed-*/")):
    if not folder.is_dir():
        continue
    p = folder / "results"
    rows = (
        [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []
    )
    if len(rows) != 3:
        print(folder.name, "incomplete", len(rows))
        continue

    def total(k):
        return sum(r[k] for r in rows)

    print(
        folder.name,
        round(total("n") / total("decode"), 2),
        "tok/s",
        statistics.median(r["ttft"] for r in rows),
        "median TTFT",
        round(total("decode") + total("ttft"), 2),
        "seconds",
        round(total("read_mib") / 1024, 1),
        "GiB reads",
        total("passed"),
        "/",
        total("total"),
        "same",
        total("same"),
        "max swap delta",
        max(r["swap"] for r in rows),
    )
