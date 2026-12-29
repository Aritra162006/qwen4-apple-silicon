# Reading the evidence

The [audit matrix](../audit-20261229-0210/matrix.md) uses prompt occupancy. Each completed ladder request produced 257 tokens and 256 post-first-token intervals. MTP can emit multiple tokens in a burst. Stream gaps and per-token compute latency are different quantities. Cold server launches can reuse OS caches. The repeated 183-token 1 GiB result averages runs a, b and c only.

![Throughput](../assets/tps.svg)
![First token](../assets/ttft.svg)

Strict starts-with recall failed at 4K, 8K and 16K because a heading preceded all three markers. 32K passed. The earlier 65,559-token sample used disk KV and 19 outputs. Its 18 intervals do not qualify it for this chart.

![Transfer](../assets/transfer.svg)

The [matched rows](../optimization-20261229-0314/results/matched.jsonl) include reads, submissions and completion. Rereads and comparisons occurred afterwards. The historical comparison CSV places 128.11 in the B1 row as a reference. That number belongs to the generic microbenchmark. B1 inference was 7.66 tokens/s on 183 input tokens.

![Threads](../assets/threads.svg)
![Lookups](../assets/cache.svg)
![Budget](../assets/memory.svg)

Memory bars reproduce [audit 05](../audit-20261229-0210/05-MEMORY-BUDGET.md), including linear KV estimates. RSS cannot be added to them. 32K expert reads during prefill are cumulative returned bytes. Decode counters of 152.82 MiB returned per interval and 141.28 MiB process reads per interval have separate accounting. Neither measures physical NAND traffic.

The historical suite divides total generated intervals by total decode time across three JavaScript tasks. Compare [suite notes](../BENCHMARKS.md) and [follow-up](speed.md). Run `python3 -B scripts/charts.py` at repository root to regenerate these SVGs from the retained rows.
