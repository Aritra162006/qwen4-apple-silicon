"""One-shot validation. No service or login changes."""

import json
import subprocess as sp
import sys
import time
from pathlib import Path

files = [
    Path("models") / x["rfilename"]
    for x in json.load(open("logs/orag.json"))["siblings"]
    if "2.6bpw-" in x["rfilename"]
]
assert len(files) == 2
start = time.monotonic()
while not all(x.is_file() for x in files):
    if time.monotonic() - start > 6 * 3600:
        sys.exit("Validation expired waiting for weights")
    if "Digest mismatch" in Path("logs/weights").read_text():
        sys.exit("Invalid weights")
    time.sleep(15)
if not all("verified " + p.name in Path("logs/weights").read_text() for p in files):
    sys.exit("Verification record missing")
print("Both SHA-256 digests passed. Starting validation.", flush=True)
if Path("data/runtime.pid").exists():
    sys.exit("Runtime already active. Skipping unattended test.")
r = sp.run(["./validate.sh"])
print("Validation exit", r.returncode, flush=True)
