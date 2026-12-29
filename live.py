"""Offline, fixed synthetic probes. Model-generated JS runs only under shell.sb."""

import fcntl
import http.client
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

from agent import command
from runtime import alive, health, stats


def request(body, endpoint="/v1/chat/completions", timeout=3600):
    c = http.client.HTTPConnection("127.0.0.1", 19372, timeout=timeout)
    c.request("POST", endpoint, json.dumps(body), {"Content-Type": "application/json"})
    r = c.getresponse()
    if r.status != 200:
        raise RuntimeError(r.status, r.read()[:350])
    return r


def call(prompt, tag, limit=256, cache=False):
    body = dict(
        model="qwen4",
        messages=[dict(role="user", content=prompt)],
        stream=True,
        temperature=0,
        max_tokens=limit,
        cache_prompt=cache,
        chat_template_kwargs={"enable_thinking": False},
        stream_options={"include_usage": True},
    )
    pressure, swap = stats()
    assert pressure == 1 and alive() and health()
    t = time.monotonic()
    stamp = time.time()
    r = request(body)
    answer = ""
    first = None
    usage = {}
    timings = {}
    reason = ""
    for line in r:
        if not line.startswith(b"data: ") or b"[DONE]" in line:
            continue
        d = json.loads(line[6:])
        if "error" in d:
            raise RuntimeError(d["error"])
        usage = d.get("usage") or usage
        timings = d.get("timings") or timings
        for item in d.get("choices", []):
            delta = item.get("delta", {})
            a = delta.get("content") or ""
            b = delta.get("reasoning_content") or ""
            if (a or b) and first is None:
                first = time.monotonic() - t
            answer += a
            reason += b
    elapsed = time.monotonic() - t
    rows = [
        l.split()
        for l in Path("logs/health").read_text().splitlines()
        if l.split() and float(l.split()[0]) >= int(stamp) and len(l.split()) >= 6
    ]
    pressure2, swap2 = stats()
    samples = [list(map(int, r[6:9])) for r in rows if len(r) == 9 and r[6] != "-1"]
    io = {}
    if samples:
        io = dict(
            peak_physical_mib=round(max(r[0] for r in samples) / 2**20, 1),
            disk_read_mib=round((samples[-1][1] - samples[0][1]) / 2**20, 1),
            disk_write_mib=round((samples[-1][2] - samples[0][2]) / 2**20, 1),
        )
    return answer, dict(
        tag=tag,
        kv=os.getenv("LOCAL_KV", "baseline"),
        batch_profile=os.getenv("LOCAL_SMALL_BATCH", "0"),
        time=stamp,
        seconds=round(elapsed, 3),
        ttft=round(first, 3) if first else None,
        usage=usage,
        reasoning_chars=len(reason),
        tps=timings.get("predicted_per_second"),
        prefill=timings.get("prompt_per_second"),
        peak_rss_mib=round(max([int(x[4]) for x in rows] + [0]) / 1024, 1),
        pressure=max([pressure2] + [int(x[2]) for x in rows]),
        swap_delta=swap2 - swap,
        **io,
    )


def record(data):
    with open("logs/live.jsonl", "a") as f:
        print(json.dumps(data), file=f)
    print(json.dumps(data), flush=True)


def coding(infer=call, save=record, folder=Path("logs")):
    cases = [
        (
            "runs",
            "Implement runs(xs) returning consecutive runs as [value,count] pairs. Inputs are integer arrays, possibly empty.",
            [([], []), ([2, 2, 0, 2], [[2, 2], [0, 1], [2, 1]]), ([-1], [[-1, 1]])],
        ),
        (
            "merge",
            "Implement merge(xs) taking unsorted [start,end] closed integer intervals. Return a sorted union, merging shared endpoints. Do not mutate the input.",
            [
                ([], []),
                ([[2, 3], [0, 2], [4, 5]], [[0, 3], [4, 5]]),
                ([[1, 9], [4, 6], [0, 1]], [[0, 9]]),
            ],
        ),
        (
            "balanced",
            "Implement balanced(s) to check matching (), [] and {} brackets, ignoring all other text. Return boolean.",
            [
                ("", True),
                ("([)]", False),
                ("x{[()]}", True),
                (")", False),
                ("([", False),
            ],
        ),
    ]
    for fn, task, cases in cases:
        answer, data = infer(
            "Return only a JavaScript function declaration, without Markdown, explanation or tests. "
            + task,
            fn,
            384,
        )
        source = re.sub(r"^\s*```\w*\s*|\s*```\s*$", "", answer.strip())
        with tempfile.TemporaryDirectory(dir="work") as tmp:
            wd = Path(tmp).resolve()
            (wd / "solution.js").write_text(source + "\n;module.exports=" + fn + ";")
            (wd / "check.js").write_text(
                """const f=require('./solution.js'),assert=require('node:assert/strict');let passed=0;for(const [x,y] of """
                + json.dumps(cases)
                + """){const copy=structuredClone(x);try{assert.deepEqual(f(x),y);assert.deepEqual(x,copy);passed++}catch{}}console.log('verified',passed);"""
            )
            try:
                result = command("node --max-old-space-size=64 check.js", wd, timeout=5)
            except Exception:
                result = "failed"
            matched = re.search("verified (\\d+)", result)
            data.update(passed=int(matched[1]) if matched else 0, total=len(cases))
            (folder / (fn + ".txt")).write_text(source)
            save(data)


def recall(n):
    # Deterministic synthetic records. Different retrieval targets at three positions.
    import random

    rng = random.Random(231 + n)
    markers = ["AX" + str(rng.randrange(10000, 99999)) for _ in range(3)]

    def make(count):
        blocks = ["Project identifier ledger. Read these records."]
        for j in range(3):
            blocks += [
                " Record entry " + str(j + 1) + " secret label = " + markers[j] + ".",
                " blue" * (count // 3),
            ]
        return (
            "".join(blocks)
            + " Return exactly the three secret labels of entries 1, 2, 3, in order, separated by spaces, without any other text."
        )

    prompt = make(n)

    def length(p):
        return len(json.load(request({"content": p}, "/tokenize"))["tokens"])

    actual = length(prompt)
    prompt = make(int((n - 50) * n / actual))
    prompt = prompt.replace(
        " Return exactly", " pad" * max(0, n - length(prompt)) + " Return exactly"
    )
    answer, data = call(prompt, "context" + str(n), 48)
    data.update(
        passed=sum(x in answer for x in markers),
        total=3,
        exact=" ".join(markers) == answer.strip(),
        prompt_estimate=length(prompt),
    )
    record(data)
    return (
        data["passed"] == 3
        and data["pressure"] == 1
        and data["swap_delta"] < 128
        and data["usage"]["prompt_tokens"] >= n
    )


if __name__ == "__main__":
    lock = open("data/agent.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for arg in sys.argv[1:]:
        if arg == "code":
            coding()
        elif not recall(int(arg)):
            sys.exit("Recall or resource gate failed")
