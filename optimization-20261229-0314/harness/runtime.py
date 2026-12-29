import fcntl
import http.client
import json
import os
import re
import shutil
import signal
import subprocess as sp
import sys
import time
from pathlib import Path

from resources import counters

root = Path.cwd()
pidfile = Path("data/runtime.pid")
server = Path("runtime.path").read_text().strip()


def health():
    try:
        c = http.client.HTTPConnection("127.0.0.1", 19372, timeout=2)
        c.request("GET", "/health")
        r = c.getresponse()
        return r.status == 200 and json.loads(r.read()).get("status") == "ok"
    except Exception:
        return False


def stats():
    raw = sp.check_output(
        ["sysctl", "-n", "kern.memorystatus_vm_pressure_level", "vm.swapusage"],
        text=True,
    )
    return int(raw.splitlines()[0]), float(re.search(r"used =\s*([0-9.]+)M", raw)[1])


def alive():
    if not pidfile.exists():
        return False
    pid = int(pidfile.read_text())
    return (
        "runtime.py supervise"
        in sp.run(
            ["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True
        ).stdout
    )


def supervise(which):
    lock = open("data/runtime.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    pressure, start = stats()
    if pressure != 1:
        raise SystemExit("Memory pressure elevated")
    if which == "gemma":
        model = (
            Path(os.environ["USER_HOME"])
            / ".cache/openwhispr/models/google_gemma-3-4b-it-Q4_K_M.gguf"
        )
    else:
        files = [
            x
            for x in json.load(open("logs/orag.json"))["siblings"]
            if "2.6bpw-" in x["rfilename"]
        ]
        if len(files) != 2 or any(
            not (Path("models") / x["rfilename"]).exists()
            or (Path("models") / x["rfilename"]).stat().st_size != x["size"]
            for x in files
        ):
            raise SystemExit("Download incomplete")
        model = Path("models") / files[0]["rfilename"]
    if not model.is_file():
        raise SystemExit("Missing model")
    args = [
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
        os.getenv("LOCAL_CONTEXT", "16384"),
        "-b",
        "256",
        "-ub",
        "128",
        "-t",
        "4",
        "--cache-ram",
        "0",
        "--lazy-mode",
        "on",
        "--no-warmup",
        "--no-context-shift",
        "-ngl",
        "99",
        "--alias",
        "qwen4" if which != "gemma" else "gemma",
        "--jinja",
    ]
    if which != "gemma":
        args += ["--cpu-moe"]
        if which == "history" and os.getenv("LOCAL_HISTORY_CHECK") == "1":
            args += ["--moe-cache-mib", "512"]
        if which == "fast":
            args += [
                "--moe-cache-mib",
                "1024",
                "--spec-type",
                "draft-mtp",
                "--spec-draft-n-max",
                "4",
            ]
        kv = os.getenv("LOCAL_KV", "baseline")
        if kv == "disk":
            folder = root / "data" / "sparse-kv"
            folder.mkdir(mode=0o700, exist_ok=True)
            args += ["--kv-offload-dir", str(folder)]
        elif kv == "q8k":
            args += ["-ctk", "q8_0"]
        elif kv != "baseline":
            raise SystemExit("Unknown KV profile")
        if os.getenv("LOCAL_SMALL_BATCH") == "1":
            args[args.index("-b") + 1] = "128"
            args[args.index("-ub") + 1] = "64"
        print(
            "Local config",
            kv,
            "context",
            args[args.index("-c") + 1],
            "ubatch",
            args[args.index("-ub") + 1],
            flush=True,
        )

    def stop(*_):
        raise SystemExit()

    signal.signal(signal.SIGTERM, stop)
    if os.getenv("LOCAL_OFFLINE") == "1":
        args = ["sandbox-exec", "-f", str(root / "local-server.sb"), *args]
    p = sp.Popen(args)
    pidfile.write_text(str(os.getpid()))
    try:
        with open("logs/health", "a") as out:
            while p.poll() is None:
                pressure, swap = stats()
                rss = sp.run(
                    ["ps", "-p", str(p.pid), "-o", "rss=,%cpu="],
                    capture_output=True,
                    text=True,
                ).stdout.strip()
                print(
                    int(time.time()),
                    which,
                    pressure,
                    swap,
                    rss,
                    *(counters(p.pid) or (-1, -1, -1)),
                    file=out,
                    flush=True,
                )
                if (
                    pressure != 1
                    or swap - start > 512
                    or shutil.disk_usage(".").free < 8 * 2**30
                ):
                    print("Stopped under resource pressure")
                    break
                time.sleep(2)
    finally:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(8)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()
        pidfile.unlink(missing_ok=True)


def main():
    action = sys.argv[1]
    if action == "supervise":
        supervise(sys.argv[2])
        return
    if action == "status":
        print(
            "supervised",
            alive(),
            "ready",
            health(),
            "pressure, swap MiB",
            stats(),
            "free GiB",
            round(shutil.disk_usage(".").free / 2**30, 1),
        )
        from diagnostics import progress

        progress()
        return
    if action == "stop":
        if alive():
            os.kill(int(pidfile.read_text()), signal.SIGTERM)
            for i in range(100):
                if not alive():
                    return
                time.sleep(0.15)
            raise SystemExit("Stop timeout")
        return
    if alive() or health():
        raise SystemExit("Runtime or port already in use")
    logfile = "logs/fast-runtime" if sys.argv[2:] == ["fast"] else "logs/runtime"
    if sys.argv[2:] == ["history"]:
        logfile = "logs/history-server"
    with open(logfile, "w") as out:
        p = sp.Popen(
            [
                sys.executable,
                "runtime.py",
                "supervise",
                sys.argv[2] if len(sys.argv) > 2 else "qwen",
            ],
            stdout=out,
            stderr=out,
            stdin=sp.DEVNULL,
            start_new_session=True,
        )
    for i in range(180):
        if p.poll() is not None:
            raise SystemExit(f"Start failed. See {logfile}")
        if alive() and health():
            print("Ready")
            return
        time.sleep(1)
    p.terminate()
    raise SystemExit("Startup timeout")


if __name__ == "__main__":
    main()
