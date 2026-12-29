"""Re-check saved functions on generated edge cases in the existing offline sandbox."""

import itertools
import json
import random
import sys
import tempfile
from pathlib import Path

from agent import command


def sample():
    rng = random.Random(417)
    for _ in range(1000):
        xs = [rng.randrange(-3, 4) for _ in range(rng.randrange(40))]
        yield "runs", xs, [[x, len(list(g))] for x, g in itertools.groupby(xs)]
        spans = [
            sorted(rng.sample(range(-40, 41), 2)) for _ in range(rng.randrange(12))
        ]
        if spans and rng.random() < 0.5:
            spans.append(spans[0][:])
        union = []
        for a, b in sorted(spans):
            if not union or a > union[-1][1]:
                union.append([a, b])
            else:
                union[-1][1] = max(b, union[-1][1])
        yield "merge", spans, union
        text = "abc"
        for _ in range(rng.randrange(10)):
            l, r = rng.choice(["()", "[]", "{}"])
            text = rng.choice([l + text + r, text + l + r, l + r + text])
        if rng.random() < 0.5:
            i = rng.randrange(len(text))
            text = text[:i] + rng.choice("[](){})") + text[i:]
        yield "balanced", text, len(text) % 2 == 1


def check(folder):
    scores = {}
    cases = list(sample())
    with tempfile.TemporaryDirectory(dir="work") as tmp:
        wd = Path(tmp).resolve()
        for fn in ["runs", "merge", "balanced"]:
            data = [(x, y) for name, x, y in cases if name == fn]
            source = (folder / (fn + ".txt")).read_text()
            (wd / "solution.js").write_text(source + "\n;module.exports=" + fn + ";")
            (wd / "check.js").write_text(
                """const fn=require('./solution.js'), a=require('node:assert/strict');let ok=0;for(const [x,y] of """
                + json.dumps(data)
                + """){const copy=structuredClone(x);try{a.deepEqual(fn(x),y);a.deepEqual(x,copy);ok++}catch{}}console.log(ok)"""
            )
            output = command("node --max-old-space-size=64 check.js", wd, timeout=8)
            scores[fn] = (
                int(output.splitlines()[-1]) if output.startswith("exit 0\n") else 0
            )
    print(folder, scores, flush=True)


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        check(Path(folder))
