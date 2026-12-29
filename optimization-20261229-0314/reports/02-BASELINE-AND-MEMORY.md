# Baseline And Memory

[Baseline](../BASELINE.md). Estimated MiB for 16/32/64K from audit 05: main KV 320/640/1280, index 80/160/320, recurrent 63.09, Metal weights 1571, cache 508.02, CPU/Metal compute 7.27/168.33, output 0.95, staging 64 (zero for eligible direct reader). Partial totals 2783/3183/3983. Do not add mappings or RSS. Main experts 9000 MiB, lazy table 11520 MB, next-token routed weights 432 MiB. Shared draft weights, separate draft context. Driver, fragmentation, extra host tiers and allocation peaks unresolved.

14:08 snapshot 22 GiB disk free, swap 1151.94 MiB. B5 reduced stopped at ~1160 MiB sampled footprint and 1465 MiB RSS. B6 without draft stopped at 779 MiB footprint and 2167 MiB RSS during prefill. Both reached pressure 2 without swap growth. Initial compressor pages 249887 for B5. See benchmarks/system.jsonl. Removing draft alone did not prevent pressure. File-backed working set and global compression warrant tracing. No single allocation identified.

llama-context.cpp destructor compares scheduler allocation to reservation. 165.16 vs 151.29 MiB describes a 13.87 MiB difference at shutdown. Reallocation or reuse is plausible. A leak needs repeated allocation/lifetime measurements.
