# Occupancy and recall

See [full matrix](matrix.md). Fields in profile names are prompt target Ki, compute threads, cache MiB, MTP width, variant, optional allocation override. Tiny = 8K capacity. Baseline short = 16K. Long = target + 1024. First request means cold server, not cold OS. 16K and above used sparse KV. Prompt comprises code, prose and JSON rows with changing integers and three markers. Recall column is strict starts-with. 4K, 8K and 16K added a heading but contained all markers in order. 32K passed strict. The 257-token output cap truncates the tips task. This tests retrieval and throughput, not completion of all 100 tips. Same marker strings across trials limit generalization.

|Populated|TTFT s|Decode t/s|Markers in order|
|---:|---:|---:|---:|
|4,222|89.32|9.68|3/3|
|8,307|166.54|9.76|3/3|
|16,506|342.28|8.69|3/3|
|32,875|691.31|8.38|3/3|
|64K target|aborted|unknown|unknown|

64K MTP aborted after last progress 10,765. Baseline disk KV retry stopped after 13. Both pressure 2, no sampled swap change. The first interruption also exposed missing usage handling in run.py, now explicit. Historical events.txt shows just 18 intervals each at 32,791 and 65,559, 5.77 and 3.34 t/s. Historical 128K disk record logs/disk128 likewise is a short recall result. No matched long speedup claim. The historical 32K prompt took 380 s vs 691 s here. Decode improvements alone cannot justify longer TTFT across different prompts.
