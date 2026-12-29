import fcntl
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

lock = open("data/download.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
d = json.load(open("logs/orag.json"))
assert d["sha"] == "9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b"
folder = Path("models")
folder.mkdir(exist_ok=True)
files = [s for s in d["siblings"] if "2.6bpw-" in s["rfilename"]]
assert len(files) == 2


def check():
    need = sum(
        s["size"]
        - sum(
            p.stat().st_size
            for p in [folder / s["rfilename"], folder / (s["rfilename"] + ".part")]
            if p.exists()
        )
        for s in files
    )
    if shutil.disk_usage(".").free < need + 9 * 2**30:
        raise SystemExit("Insufficient space for weights + 9 GiB reserve")


for s in files:
    check()
    f = folder / s["rfilename"]
    part = f.with_suffix(".gguf.part")
    if not f.exists() and (not part.exists() or part.stat().st_size < s["size"]):
        url = (
            "https://huggingface.co/oracomputing/Qwen4-35B-A3B-Ora-GGUF/resolve/"
            + d["sha"]
            + "/"
            + f.name
        )
        with subprocess.Popen(
            [
                "curl",
                "-fsSL",
                "--retry",
                "2",
                "--speed-limit",
                "16384",
                "--speed-time",
                "60",
                "-C",
                "-",
                "-o",
                part,
                url,
            ]
        ) as p:
            while p.poll() is None:
                if shutil.disk_usage(".").free < 9 * 2**30:
                    p.terminate()
                    raise SystemExit("Disk reserve reached")
                time.sleep(3)
            if p.returncode:
                raise SystemExit(p.returncode)
    with open(f if f.exists() else part, "rb") as h:
        if hashlib.file_digest(h, "sha256").hexdigest() != s["lfs"]["sha256"]:
            raise SystemExit("Digest mismatch " + f.name)
    if not f.exists():
        part.rename(f)
    print("verified", f.name, flush=True)
