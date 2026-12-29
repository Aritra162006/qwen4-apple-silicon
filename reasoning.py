"""Run bounded Metal requests without conversation or prompt caching."""

import fcntl
import json
import os
import shutil
import signal
import sys
import time
from pathlib import Path

from agent import route, sensitive
from metal_lab import MetalRequest
from runtime import alive, health, stats


def one(prompt, tier, limit):
    start = time.monotonic()
    engine = MetalRequest(tier > 1, tier)
    try:
        result = engine.run(prompt, tier, limit)
        result["startup"] = round(time.monotonic() - start - result["seconds"], 3)
        return result
    finally:
        engine.close()


def select(prompt, mode):
    if mode not in ("auto", "T1", "T2", "T3"):
        raise ValueError("Select auto, T1, T2 or T3")
    if not prompt.strip() or sensitive.search(prompt.encode()) or "<|" in prompt:
        raise ValueError("Use a plain, non-sensitive prompt")
    return int(route(prompt, mode)[0][1])


def infer(prompt, mode="auto", limit=192, fallback=True):
    tier = select(prompt, mode)
    try:
        result = one(prompt, tier, limit)
    except (RuntimeError, TimeoutError, BrokenPipeError) as err:
        if tier == 1 or not fallback or "Resource gate" in str(err) or stats()[0] != 1:
            raise
        print(f"T{tier} failed. Retrying once in a new T1 process.", file=sys.stderr)
        result = one(prompt, 1, limit)
    result["requested"] = mode
    return result


cases = [
    ("Return only the sum of 23 and 19.", "42"),
    (
        "Debug this JavaScript expression mentally. Reply only with its integer value. [2,3,4].map(x=>x*x).reduce((a,b)=>a+b,0)",
        "29",
    ),
    (
        "Architecture build order: D needs B and C. B needs A. C needs A. Sort alphabetically when tied. Return only the four letters in valid order without spaces.",
        "ABCD",
    ),
]


def compare():
    pressure, swap = stats()
    assert pressure == 1
    for i, (task, answer) in enumerate(cases):
        if i < int(os.getenv("START_CASE", "0")):
            continue
        auto = route(task, "auto")[0]
        for mode in ["auto", *[m for m in ["T1", "T2", "T3"] if m != auto]]:
            if stats()[1] - swap > 384:
                raise SystemExit("Cumulative swap gate")
            r = infer(task, mode, 10, False)
            log = Path("logs/metal-engine").read_text()
            assert r["tier"] == int((auto if mode == "auto" else mode)[1])
            if r["tier"] > 1:
                assert f"T={r['tier']} core=[12,28)" in log
            r.update(
                case=i,
                ok=r["answer"] == answer,
                wall=round(r["startup"] + r["seconds"], 3),
            )
            shutil.copy("logs/metal-engine", f"logs/probe-{i}-{r['tier']}")
            print(json.dumps(r), flush=True)
            if i == 0 and not r["ok"]:
                raise SystemExit("Control failed")
            time.sleep(2)


def batch(tasks, mode, limit, testing=False):
    if not 1 <= len(tasks) <= 8:
        raise ValueError("Supply 1 to 8 independent prompts")
    tiers = [select(text, mode) for text, _, _ in tasks]
    depth = max(tiers)
    start = time.monotonic()
    engine = MetalRequest(depth > 1, depth)
    try:
        print(
            "startup", round(time.monotonic() - start, 3), file=sys.stderr, flush=True
        )
        for (question, i, omega), tier in zip(tasks, tiers):
            tier = min(tier, engine.depth)
            try:
                result = engine.run(question, tier, limit, omega)
            except (RuntimeError, TimeoutError, BrokenPipeError) as err:
                if (
                    testing
                    or tier == 1
                    or "Resource gate" in str(err)
                    or stats()[0] != 1
                ):
                    raise
                engine.close()
                engine = None
                print("Loop failed. Continuing batch at T1.", file=sys.stderr)
                engine = MetalRequest(False, 1)
                result = engine.run(question, 1, limit)
            if testing:
                result.update(case=i, ok=result["answer"] == cases[i][1])
            print(json.dumps(result), flush=True)
            if testing and i == 0 and not result["ok"]:
                raise SystemExit("Switch control failed")
    finally:
        if engine is not None:
            engine.close()


if __name__ == "__main__":
    lock = open("data/agent.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    runtime_lock = open("data/runtime.lock", "a")
    fcntl.flock(runtime_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    if alive() or health():
        raise SystemExit("Stop the baseline first with ./mac stop")
    if sys.argv[1:] == ["--compare"]:
        compare()
    elif sys.argv[1:] == ["--switch-test"]:
        batch(
            [
                (cases[i][0], i, w)
                for i, w in [(0, 0), (1, 0), (2, 0), (0, 0), (1, 0.25)]
            ],
            "auto",
            10,
            True,
        )
    elif sys.argv[1:2] == ["--batch"]:
        batch([(q, None, 0) for q in sys.argv[2:]], os.getenv("MODE", "auto"), 192)
    else:
        mode = os.getenv("MODE", "auto")
        text = " ".join(sys.argv[1:]) or input("Question > ")
        r = infer(text, mode)
        print(
            "Metal T%d, %.2f s including startup"
            % (r["tier"], r["startup"] + r["seconds"]),
            file=sys.stderr,
        )
        if r["truncated"]:
            print("Output truncated at token limit.", file=sys.stderr)
        print(r["answer"])
