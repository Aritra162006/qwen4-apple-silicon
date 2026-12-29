# SIMULATED cache replay

Run `python3 experiments/probe.py` from the optimization directory. See experiments/replay.jsonl for 512/768/1024 MiB. MCT1 adaptive trace, first third for popularity training and remaining two thirds cold-start evaluation. Equal slot count per layer constrained by aggregate bytes. Every unique demand within each record executes sequentially with mandatory admission. MIN uses future knowledge only for offline comparison.

At 512 MiB, LRU scored 13.98% hits and 49.324 GiB misses, static prior plus recency 23.82% and 43.654 GiB, online LFU 29.41% and 40.461 GiB, decayed frequency 29.20% and 40.581 GiB, MIN 48.30% and 29.599 GiB. Prior failed to beat online frequency. No prefetch. These exclude metadata and simultaneous pinning. Production already promotes by decayed frequency across layer groups. No measured runtime win. Missing request boundaries, phase and wait records prevent request-specific validation and measured cost weighting.
