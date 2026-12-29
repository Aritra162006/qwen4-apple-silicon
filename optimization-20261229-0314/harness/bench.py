import json
import pathlib
import statistics
import subprocess as sp
import time


def graph(tool, **args):
    r = sp.run(
        ["codebase-memory-mcp", "cli", "--json", tool],
        input=json.dumps(args),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    d = json.loads(r.stdout)
    if d.get("isError"):
        raise ValueError(d["content"][0]["text"][:300])
    return d["content"][0]["text"]


def index(path):
    return json.loads(graph("index_repository", repo_path=str(path)))["project"]


if __name__ == "__main__":
    p = pathlib.Path("fixtures/sample").resolve()
    project = index(p)

    def search(n):
        return graph("search_graph", project=project, name_pattern="^" + n + "$")

    times = []
    for n, f in zip(
        "ticks Timer elapsed clamp label".split(), "clock main main clock main".split()
    ):
        t = time.monotonic()
        s = search(n)
        times.append(time.monotonic() - t)
        print(n, f + ".ts" in s, s[:120])
    print("median ms", statistics.median(times) * 1000)
    print(graph("search_code", project=project, pattern="ticks")[:400])
    a = p / "clock.ts"
    orig = a.read_bytes()
    try:
        a.write_bytes(orig + b"\nexport function sampleBenchMarker(){ return 2; }\n")
        t = time.monotonic()
        index(p)
        print(
            "refresh", time.monotonic() - t, "clock.ts" in search("sampleBenchMarker")
        )
    finally:
        a.write_bytes(orig)
        index(p)
    assert "clock.ts" not in search("sampleBenchMarker")
