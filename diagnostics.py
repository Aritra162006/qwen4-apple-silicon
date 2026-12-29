"""Read-only local installation and download checks."""

import json
import shutil
import subprocess as sp
import sys
import time
from pathlib import Path


def progress():
    d = json.loads(Path("logs/orag.json").read_text())
    expected = received = verified = 0
    last = 0
    for s in d["siblings"]:
        if "2.6bpw-" not in s["rfilename"]:
            continue
        expected += s["size"]
        final = Path("models") / s["rfilename"]
        p = final if final.exists() else final.with_suffix(".gguf.part")
        if p.exists():
            stat = p.stat()
            received += min(stat.st_size, s["size"])
            last = max(last, stat.st_mtime)
            verified += int(final == p and stat.st_size == s["size"])
    print(
        f"Qwen4 {received / 1e9:.2f} / {expected / 1e9:.2f} GB ({received / expected:.1%}), finalized shards {verified}/2"
    )
    if last and verified < 2:
        print(f"Last file update {max(0, int(time.time() - last))} seconds ago")
    if (
        verified == 2
        and Path("logs/live-recovery").exists()
        and "recall True exit 0" in Path("logs/live-recovery").read_text()
        and "b13759" in Path("runtime.path").read_text()
    ):
        print("Recorded b13759 test: live session recovery passed. See BENCHMARKS.md.")
        return
    for label, f in [("Transfer", "weights"), ("Initial validation", "validation")]:
        p = Path("logs") / f
        if p.exists() and p.stat().st_size:
            print(label, p.read_text(errors="replace").splitlines()[-1][:140])


def doctor():
    progress()
    missing = []
    for exe in [
        "git",
        "node",
        "ffprobe",
        "ffmpeg",
        "sandbox-exec",
        "codebase-memory-mcp",
        "engram",
        "dsh",
        Path("runtime.path").read_text().strip(),
    ]:
        if not shutil.which(exe):
            missing.append(exe)
    for f in [
        "local.yml",
        "shell.sb",
        "offline.sb",
        "local-server.sb",
        "budget.py",
        "resources.py",
        "speed_summary.py",
        "live_scene.py",
        "live_history.py",
        "fixtures/bounce/motion.mjs",
        "fixtures/bounce/render.mjs",
        "fixtures/sample/clock.ts",
        "fixtures/sample/main.ts",
        "bin/bridge.py",
        "run.sh",
        "./mac",
    ]:
        if not Path(f).is_file():
            missing.append(f)
    import os

    for target in ("Local Agent.command", "run.sh", "mac"):
        if not os.access(target, os.X_OK):
            missing.append(target + " (executable)")
    if sys.version_info < (3, 14):
        missing.append("Python 3.14+")
    if shutil.which("node"):
        print(
            "Node",
            sp.check_output(["node", "--version"], text=True).strip(),
            "Python",
            sys.version.split()[0],
        )
    print("Disk free", round(shutil.disk_usage(".").free / 2**30, 1), "GiB")
    for state in ["data", "models", "logs"]:
        if Path(state).stat().st_mode & 0o077:
            print("Check privacy of", state)
    print("Projects", len(list(Path("data/projects").glob("*/src"))))
    if missing:
        raise SystemExit("Missing " + ", ".join(missing))
    print("Required tools found. This does not exercise inference.")
    for kind in ("scene", "history"):
        recent = sorted(
            Path("logs").glob(kind + "-*/summary.json"), key=lambda p: p.stat().st_mtime
        )
        if recent:
            print("Last recorded", kind, "check", recent[-1])


if __name__ == "__main__":
    doctor()
