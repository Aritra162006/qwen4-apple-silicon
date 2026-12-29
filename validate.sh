#!/bin/bash
set -eu
cd "$(dirname "$0")"
./mac start
trap './mac stop' EXIT
./mac benchmark
python3 - <<'PY'
from pathlib import Path
import json
r=[json.loads(l) for l in Path('logs/measure.jsonl').read_text().splitlines()][-4:]
assert len(r)==4 and all(x['ok'] and x['model']=='qwen4' for x in r) and r[2]['tool'] and r[3]['target']==8192
PY
export LOCAL_CHECK=1
name="smoke-$$"
./mac init "$name" fixtures/sample
./mac ask "$name" 'Use graph symbols to locate ticks and report its source file and exact return expression. Do not edit anything.'
