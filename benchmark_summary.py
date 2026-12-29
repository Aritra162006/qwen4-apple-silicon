"""Render measured numbers only, keeping older and current runs separate."""

import json
import statistics
from pathlib import Path


def rows(filename):
    for l in Path(filename).read_text().splitlines():
        try:
            yield json.loads(l)
        except ValueError:
            pass


if __name__ == "__main__":
    tests = list(rows("logs/live.jsonl"))
    code = [r for r in tests if r["tag"] in ("runs", "merge", "balanced")][-3:]
    n = sum(r["usage"]["completion_tokens"] - 1 for r in code)
    t = sum(r["seconds"] - r["ttft"] for r in code)
    print(
        "JS",
        sum(r["passed"] for r in code),
        "/",
        sum(r["total"] for r in code),
        "weighted decode",
        round(n / t, 2),
        "TTFT median",
        statistics.median(r["ttft"] for r in code),
    )
    for r in tests:
        if r["tag"].startswith("context"):
            print(
                r["tag"],
                r["usage"]["prompt_tokens"],
                r["passed"],
                r["ttft"],
                r["pressure"],
                r["swap_delta"],
                r["peak_rss_mib"],
            )
    for file in [
        "logs/isolated-loops",
        "logs/noadapt",
        "logs/switch-test",
        "logs/metal-compare",
    ]:
        if not Path(file).exists():
            continue
        trials = list(rows(file))
        for tier in [1, 2, 3]:
            results = [r for r in trials if r["tier"] == tier and not r.get("omega")]
            if results:
                print(
                    file,
                    tier,
                    len(results),
                    sum(r["ok"] for r in results),
                    round(statistics.median(r["seconds"] for r in results), 2),
                )
    for file in [
        "logs/edit-result",
        "logs/preserve-check",
        "logs/budget-result",
        "logs/depth-result",
        "logs/df2-result",
        "logs/sync-result",
    ]:
        if Path(file).is_file():
            for row in rows(file):
                if isinstance(row, dict):
                    print(
                        file,
                        {
                            k: v
                            for k, v in row.items()
                            if k
                            not in (
                                "engine",
                                "pid",
                                "usage",
                                "omega",
                                "startup",
                                "same_text",
                                "tokens",
                                "final_tokens",
                                "reasoning_tokens",
                                "truncated",
                                "prompt_tokens",
                                "peak_footprint_mib",
                            )
                        },
                    )
