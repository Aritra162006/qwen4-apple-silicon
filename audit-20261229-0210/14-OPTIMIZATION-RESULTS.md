# Decisions

- Reuse prefix. Identical 183-token request, 179 cached and four evaluated, TTFT 5.26 → 0.35 s. Throughput unchanged. One warm pair. Retain opt-in.
- Increase cache within headroom. Same 8K capacity, comparison 9.43 → 10.66 → 12.78 mean t/s at 512 → 768 → 1024 MiB. Three fresh 1024 results 12.72, 13.16, 12.47. About 36% above the single 512 result. Peak footprint ~2.3 GiB at 1024. All markers exact, different acceptance across cache tiers. No claim of coding equivalence. Experimental command in 16.
- Historical suite (historical.jsonl) cache1024 without MTP ~11.64, MTP2 ~16.63, MTP3 ~16.29, MTP4 ~17.01, MTP8 ~12.51. Width four plus fixed 0.65 ~17.38. Confounded historical settings. No statistically established threshold advantage or true adaptive policy.
- More compute threads did not consistently help. Smaller batch failed startup under later pressure. Neither becomes default. Cache policy results are simulations only.
- Correctness first. window.patch prevents the tested 8K overcommit. recovery.py suppresses duplicate completed IDs and blocks ambiguous retries. No live promotion.
