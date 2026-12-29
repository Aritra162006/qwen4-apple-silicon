"""One supervised localhost server at a time, isolated output, same live coding suite."""

import fcntl
import json
import os
import shutil
import signal
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

import live
import measure
from resources import counters
from runtime import alive, health, server, stats

draft = "work/dflash2-Qwen4-35B-A3B-Q8_0.gguf"
profiles = {
    "mtp": ["--spec-type", "draft-mtp", "--spec-draft-n-max", "2"],
    "df4": [
        "--spec-type",
        "draft-dflash2",
        "-md",
        draft,
        "--spec-draft-n-max",
        "4",
        "--spec-draft-p-min",
        "0.3",
    ],
    "df7": [
        "--spec-type",
        "draft-dflash2",
        "-md",
        draft,
        "--spec-draft-n-max",
        "7",
        "--spec-draft-p-min",
        "0.3",
    ],
    "lookup": [
        "--spec-type",
        "ngram-simple",
        "--spec-ngram-simple-size-n",
        "3",
        "--spec-ngram-simple-size-m",
        "6",
    ],
    "cache512": ["--moe-cache-mib", "512", "--verbose"],
    "threads": ["-t", "6"],
}
for key in ("mtp", "df4", "df7", "lookup"):
    profiles["metal-" + key] = ["--moe-cache-mib", "512"] + profiles[key]
profiles["cache1024"] = ["--moe-cache-mib", "1024"]
profiles["cache1024-df7"] = profiles["cache1024"] + profiles["df7"]
profiles["cache1024-mtp"] = profiles["cache1024"] + profiles["mtp"]
for width in [4, 6, 8]:
    profiles[f"mtp{width}"] = profiles["mtp"][:-1] + [str(width)]
    profiles[f"cache1024-mtp{width}"] = profiles["cache1024"] + profiles[f"mtp{width}"]
profiles["cache1536-mtp4"] = ["--moe-cache-mib", "1536"] + profiles["mtp4"]
fast = profiles["cache1024-mtp4"]
profiles.update(
    buffered=fast,
    trace3=fast[:-1] + ["3"],
    adaptive=fast + ["--spec-draft-p-min", "0.65"],
    trace4=fast,
    split=fast + ["--moe-cache-cpu-share", "0.15"],
)
model = next(Path("models").glob("*00001-of-00002.gguf"))
locks = [open(f"data/{k}.lock", "a") for k in ["agent", "runtime"]]
for lock in locks:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
if alive() or health():
    raise SystemExit("Stop baseline first")
signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
startswap = stats()[1]


def safe():
    pressure, swap = stats()
    return (
        pressure == 1
        and swap - startswap < 384
        and shutil.disk_usage(".").free > 9 * 2**30
    )


def trial(profile):
    import re
    probe = re.fullmatch(r"long(32|64)-t(4|6|8|10)-c(512|1024)", profile)
    if probe:
        tier, threads, cache = map(int, probe.groups())
        target = tier * 1024
        kv = Path("data/sparse-kv").resolve()
        kv.mkdir(mode=0o700, exist_ok=True)
        extra = ["--moe-cache-mib", str(cache), *profiles["mtp4"],
                 "--spec-draft-p-min", "0.65", "--kv-offload-dir", str(kv),
                 "--perf", "-tb", str(threads), "-lv", "4"]
    else:
        extra = profiles[profile]
    folder = Path("logs") / f"speed-{profile}-{int(time.time())}"
    folder.mkdir(mode=0o700)
    print(folder, flush=True)
    args = [
        "sandbox-exec",
        "-f",
        "local-server.sb",
        server,
        "-m",
        str(model),
        "--host",
        "127.0.0.1",
        "--port",
        "19372",
        "--offline",
        "--no-webui",
        "--no-slots",
        "--parallel",
        "1",
        "-c",
        str(target + 1024) if probe else "16384",
        "-b",
        "256",
        "-ub",
        "128",
        "-t",
        str(threads) if probe else "4",
        "--cache-ram",
        "0",
        "--lazy-mode",
        "on",
        "--no-warmup",
        "--no-context-shift",
        "-ngl",
        "99",
        "--alias",
        "qwen4",
        "--jinja",
        "--cpu-moe",
    ] + extra
    if not safe():
        raise SystemExit("Resource limit")
    env = os.environ.copy()
    if profile == "buffered":
        env["LLAMA_MOE_CACHE_DIRECT_IO"] = "0"
    if profile in ("buffered", "trace3", "trace4", "adaptive", "split"):
        env["LLAMA_MOE_CACHE_TRACE"] = str(folder / "trace.mct")
    proc = sp.Popen(
        args, env=env, stdout=open(folder / "engine", "w"), stderr=sp.STDOUT
    )
    done = threading.Event()
    peak = 0

    def watch():
        nonlocal peak
        while not done.wait(1) and proc.poll() is None:
            try:
                sample = counters(proc.pid)
                if sample:
                    peak = max(peak, sample[0])
                ok = safe()
            except Exception as error:
                print("Monitor error", error, flush=True)
                ok = False
            if not ok:
                print("Resource gate", stats(), flush=True)
                proc.terminate()
                if not done.wait(5) and proc.poll() is None:
                    proc.kill()
                return

    threading.Thread(target=watch, daemon=True).start()
    try:
        for _ in range(100):
            if proc.poll() != None:
                raise SystemExit("Startup failed")
            if health():
                break
            time.sleep(1)
        else:
            raise SystemExit("Timeout")

        def infer(prompt, fn, limit):
            first = None
            t = time.monotonic()
            text = ""
            for line in live.request(
                dict(
                    model="qwen4",
                    messages=[dict(role="user", content=prompt)],
                    temperature=0,
                    max_tokens=limit,
                    stream=True,
                    stream_options={"include_usage": True},
                    cache_prompt=False,
                    chat_template_kwargs={"enable_thinking": False},
                ),
                timeout=180,
            ):
                if not line.startswith(b"data: ") or b"[DONE]" in line:
                    continue
                d = json.loads(line[6:])
                if "error" in d:
                    raise RuntimeError(d["error"])
                if d.get("usage"):
                    usage = d["usage"]
                for choice in d["choices"]:
                    c = choice["delta"].get("content") or ""
                    if c and first is None:
                        first = time.monotonic()
                        base = counters(proc.pid)
                    text += c
            elapsed = time.monotonic() - first
            n = usage["completion_tokens"] - 1
            read = (counters(proc.pid)[1] - base[1]) / 2**20
            return text, dict(
                tag=fn,
                ttft=round(first - t, 3),
                n=n,
                decode=round(elapsed, 3),
                tps=round(n / elapsed, 2),
                read_mib=round(read, 1),
                peak_mib=round(peak / 2**20),
                swap=stats()[1] - startswap,
            )

        def save(r):
            r["same"] = (folder / (r["tag"] + ".txt")).read_bytes() == Path(
                "logs", r["tag"] + ".txt"
            ).read_bytes()
            with open(folder / "results", "a") as f:
                print(json.dumps(r), file=f)
            print(json.dumps(r), flush=True)

        if probe:
            from long_probe import run
            run(proc, folder, target, threads, cache)
            return
        live.coding(infer, save, folder)
        if not measure.test(tool=True, process=proc, logfile=folder / "tool"):
            raise RuntimeError("Tool check failed")
    finally:
        done.set()
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(8)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait()


for name in sys.argv[1:]:
    trial(name)
