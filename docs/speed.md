# December 29 • inference and tool validation

All trials kept the original Ora 2.6 bpw shards and llama.cpp b13759. The supervised launchers remain unchanged. Trials used synthetic data and a single loopback server. No extra downloads.

| Configuration | Weighted decode tok/s | Median TTFT s | Total coding request time s | Decode reads GiB | Tool response s |
|---|---:|---:|---:|---:|---:|
| Original, historical | 5.81 | 10.178 | — | — | 17.469 |
| Fast MTP 4, historical | 17.01 | 2.800 | 32.86 | 27.9 | 6.054 |
| MTP 3 | 16.29 | 2.651 | 33.88 | 35.9 | 5.849 |
| MTP 4, minimum draft probability 0.65 | 17.38 | 2.528 | 31.87 | 26.0 | 5.772 |

The two new completed profiles each passed 11/11 assertions, 3,000 additional deterministic inputs against the same three generated JS functions, and one streamed native check(number=42) call. No net swap increase. No general accuracy guarantee. Output text can differ from the baseline. The two new trials enabled expert tracing. The 2.2% speed difference from the saved fast run is within plausible run-to-run variability. Keep this candidate isolated. It still needs about 73% more throughput to reach 30.

The probability threshold run accepted 320 of 356 proposed tokens across coding, versus 323 of 388 historically. Across coding and tool probes the trace recorded 177,920 expert selections covering 7,585 distinct layer/expert pairs (6,655 MiB of 9,000 MiB). The 1 GiB cache can retain only a subset, but many selections repeat. The trace does not measure time waiting for specific operations. See [problems](problems.md) for the interrupted buffered trial.

Use `python3 speed_summary.py` for recorded runs. For a new isolated trial with the server stopped use `./mac speed-test adaptive`. Each timestamped folder contains results, generated functions, engine output and a separate tool record. Run `python3 speed_accuracy.py logs/speed-adaptive-*` for additional input checks, and `python3 cache_trace.py logs/speed-adaptive-*/trace.mct` to summarize the completed trace. The earlier MTP 3 binary trace was overwritten by the buffered trial. Its benchmark records remain intact. Subsequent traces use separate folders.

## Live two-file tool sequence
On the saved fast profile, the actual Harness read clock.ts and main.ts and edited both files to rename RATE to FPS. Four tool results reached the model over five steps. The outputs matched the expected files byte for byte, the checkpoint was written and sandboxed Node verification passed. 79.64 s elapsed, zero swap growth. First prompt 2,638 tokens in 52.926 s, followed by 140, 132, 56 and 54 freshly evaluated tokens with prefix reuse. This used the focused read/edit tool list and measured context budgeting. See logs/fast-refactor-result and logs/fast-refactor-engine. Reproduce with python3 live_refactor.py while the fast server is running.
