# Expert locality

Historical adaptive MCT1 includes coding, prefill and tool phases. cache.py parses ordered records using the existing replay parser, de-duplicates within each batch and simulates demand in record order. 4,560 records, 101,949 batch-unique references, 7,585 distinct pairs. Median interval 1,570 references (not unique stack distance). Adjacent record ID overlap 8.4%, same-layer successive batch overlap 34–62%. Layer 3 expert 234 appeared in 114 batches. IDs across layers represent different tensors. No token phase or draft/verified labels in this trace.

|1 GiB simulation|Hit %|Logical GiB read|
|---|---:|---:|
|Global LRU|44.96|47.91|
|LFU, recency tie|49.58|44.03|
|Log frequency + recency|45.78|47.21|
|Equal per layer|41.54|50.99|
|Retain after 20 uses|45.52|47.50|
|Frequency decay|46.83|46.29|
|Last successor prefetch|34.19|109.06|
|Offline MIN, equal slots|69.90|26.22|

cache.jsonl includes 512/768 and evictions. MIN uses 900 KiB average slots and farthest future eviction, optimal for equal-size compulsory admission miss count only. LFU at 512 suggests testing frequency protection, but b13759 already promotes hits by accumulated frequency (src/llama-moe-cache.cpp:295–302). Simulation omits actual class queues, grouped slot constraints, borrow and overlapping copies. No production LFU gain established. Reject naive prefetch. Double buffering is already present. Measure time waiting to recycle staging slots before increasing depth. Aligned reads and process I/O differ from physical media traffic. See per-stage tables for hits, preads and upload waits.
