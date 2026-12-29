# What occupies memory

Header scan (metadata.py, tensors.json, metadata.txt) counted 912 tensors, 56,376,690,560 stored elements including large lookup tables, 23,388,860,896 bytes in two shards, ~3.32 bits per stored element including overhead. The 2.6 label does not describe the entire file. qwen4exp, Qwen4 pretokenizer, 248,320 tokens. 40 main blocks plus NextN. 256 routed experts per main layer, eight selected and one shared. Three 2048×512 matrices per expert. IQ2_XXS, XS and S payload per matrix 270,336, 303,104 or 335,872 bytes. Main routed pool 9,000 MiB, 32.212B parameters. One forward selects 1.007B routed parameters plus ~2.317B main nonembedding including output and shared. Uncached sum 281.25 MiB per main position before sharing across positions. NextN routed 432 MiB plus ~32.24 MiB other weights. Token table 286,064,640 bytes. Lazy per-layer table [128,160003584] uses 72 bytes per row, 11,520,258,048 total. Selected rows and file-backed ranges need not reside together.

Reference allocation model in MiB for one slot. Source logs/speed-cache512-1798485935/engine lines 4933–5029,6382–83,16295–301 and events.txt. 32K and 64K are linear F16 capacity calculations. Sparse files change residency. Do not add the following to process RSS.

|Capacity|Main KV|Indexer|RS|Metal weights|Cache|Pinned|Compute Metal + CPU|Output|Subtotal|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|16K|320|80|63.09|1571|508.02|64|168.33 + 7.27|0.95|2782.66|
|32K|640|160|63.09|1571|508.02|64|168.33 + 7.27|0.95|3182.66|
|64K|1280|320|63.09|1571|508.02|64|168.33 + 7.27|0.95|3982.66|

Partial component totals assume independent allocations and fixed compute size. Excludes draft context, model mappings (~20,259 MiB host address range), cache borrowing, staging transients, driver, filesystem, other apps and OS. Exact live physical totals and fragmentation unknown. MTP creates a draft context against shared weights. No proof of duplicate complete models. See matrix.md for measured footprint vs RSS. macOS charges file-backed pages differently from private allocations. Compressor occupancy in system.txt was ~4.50 GiB. Pressure is global, samples are discrete. Neither low task footprint nor unchanged swap guarantees headroom. 1536 gate at startup (events.txt) and fresh 1024 failure (monitor.jsonl) do not identify an individual allocation.
