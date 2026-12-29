# Feasibility bounds

Use max of independent overlapping lower bounds, never their sum. From io.jsonl the two 8-worker sweeps average 3,598 requested MiB/s. This is a scenario, not a hardware ceiling. Aligned 256 KiB requests, filesystem accounting, model ranges and compute overlap differ. At that rate 35 t/s permits 102.8 MiB/t and 25 permits 143.9 MiB/t if the reader can run throughout. For a single unshared 281.25 MiB main selection, ideal minimum byte hit fractions are 63.5% and 48.8% with no draft or alignment overhead. These are not deployed MTP requirements.

At 32K the measured 152.82 MiB/t returned by pread would require 5,349 MiB/s at 35 t/s. Holding request mix and miss size constant, the 26.2% lookup hit fraction would need to reach ~50.3% just to get under that I/O scenario. For 25 t/s the same traffic mix would require ~30.5%, **not** an observation at 64K. Process-charged 141.28 MiB/t is a different measure. 32K needs 4.18× total speedup. Even removing the full 74.49 ms upload scope leaves 44.85 ms/t under fixed remaining costs, above 28.57. At 73 cycles per 256 intervals, 418.5 ms per cycle must fall to ~100.2 ms at the same acceptance. Perfect width-four acceptance allows at most five positions/cycle, requiring ≤142.9 ms/cycle. At current cycle cost even perfect acceptance is insufficient. No GPU-only speedup can be deduced. See 03 and matrix.md.

1. Demonstrated: 8.38 t/s at 32K, short repeatability under specific conditions.
2. Plausible: prefix reuse lowers repeat TTFT when the prefix survives.
3. Engineering: reduce expert bytes and host staging, measure events, reduce sparse KV and draft memory jointly.
4. Unsupported: both target rates, claims that lighter quantization retains accuracy, or that replacing hardware is mandatory.
5. Infeasible under fixed measured cycle cost and width: 35 at 32K. Historical 64K would need ~7.5× relative to its 18 intervals, not a present bound. Sixteen GiB constrains residency. These tests cannot prove a fundamental platform limit.
