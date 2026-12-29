# Qwen4 on M4 · implementation results

**Neither native target passed.** Keep the existing installation. The best new evidence is a byte-checked reduction in transfer time. Full inference under the corrected implementation remains blocked by memory pressure.

[All configurations](results/comparison.csv) · [Individual live attempts](results/comparison.jsonl) · [Matched transfers](results/matched.jsonl) · [Source patch](patches/B6.patch) · [Reports](reports/) · [Reproduction](reports/22-REPRODUCTION-AND-ROLLBACK.md)

## Generation and feasibility · questions 1–5, 10–11

|Workload|Generation|Evidence|
|---|---:|---|
|Historical coding best|17.38 tok/s|17.01 optimized historical result, 5.81 original|
|Clean B1, 183 populated|7.66 tok/s|257 output, 256 intervals, recall passed|
|Audit 32,875 populated|8.38 tok/s|691.31 s TTFT, 47.6 tok/s prefill|
|65,536 populated|Unqualified|Earlier ~3.34 covered just 18 intervals|

The historical results are different workloads. No paired prefill, TTFT or generation gain established. No new sustained 32K or 64K trial. See [baseline](BASELINE.md), [audit matrix](../audit-20261229-0210/matrix.md), [prefill reconstruction](results/prefill.jsonl) and [bounds](reports/20-FEASIBILITY-AND-LIMITS.md).

## Metal and cache · questions 6–9, 12–18

Four trials per mode in rotating order with the same 512 projection selections per paired trial. All 120 main projection tensors were available in shard one. Deterministic IDs, eight workers, groups of 32, shared destination, completion before readback. Each trial includes reads, submission and fences. Independent rereads and byte comparisons are outside timing. The sequence is synthetic and uses real quantized model bytes. No kernel throughput is inferred.

|Transfer feature|Median ms|Upload and event submissions|Status|
|---|---:|---:|---|
|Generic setter + signal|128.11|1024|MEASURED|
|Persistent pool, single|92.68|512|MEASURED|
|Pool, groups of 16|84.41|32|MEASURED|
|Direct into shared bank|54.03|0|MEASURED|
|Out-of-order, dedup, gap merging|—|—|Implemented, UNTESTED live|
|Frequency and decay|—|—|SIMULATED, live UNTESTED|

Direct saved **74.08 ms per 512-piece batch** (57.8%). It bypasses 512 transient source allocations and 1024 submissions in this test by construction. The test retains its pool across modes. The direct runtime can omit the 64 MiB ring. Mean returned volume fell from 158.00 to 149.99 MiB by omitting alignment padding. This is not physical media traffic. [Test code](tests/matched.cpp) · [Projection offsets](results/layout.tsv)

All 8192 pieces compared exactly, including 2048 direct. The earlier B3 assertion and slot race are preserved in the record. The faulty run failed recall and accepted 0/1014 proposals. The revised pending mask flushes before wrap. B6 adds device and bounds checks, an ordered fallback for overlapping direct writes and corrects fan-out read accounting. Debug-layer checks passed. Neither command savings per generated token nor a post-change critical path is known.

No live evidence for contiguous or request-aware caching. Existing code groups consecutive compatible fills. [Trace replay](reports/07-EXPERT-CACHE-RESULTS.md) favors online frequency over the static prior. [Compression](reports/12-COMPRESSION-RESULTS.md) reconstructed all 180 sampled encodings, not the entire model. Best estimated storage saving ~0.2% with expensive reconstruction. No compressed tier or scheduling benefit demonstrated.

## Quality, recovery and limits · questions 19–30

- MTP4 historically outperformed width eight. No new decoding winner, full-model equivalence or reliable native tool qualification.
- The installed Harness completed three successive compactions, three read calls and one tool-free resume with unchanged project contents using a fixture provider. This exposed and fixed pending-tool reconciliation before summary requests. [Protocol evidence](results/protocol3.log). Real Qwen one-resume recovery, full-window compaction and independent coding tasks remain unqualified.
- No endurance pass. The 512 MiB attempts stopped under pressure. Reducing the cache to 256 MiB, slot to 4096 and batch to 128/64 still reached level 2 with and without MTP. B6 without MTP stopped after 13 prefill tokens. Swap growth was zero during those stops. [Monitor](benchmarks/monitor.jsonl) · [Memory](reports/02-BASELINE-AND-MEMORY.md)
- Historical upload dominated. SSD traffic, global unified-memory headroom and remaining compute all matter. Further guarded paired testing is worthwhile once headroom improves. Trace the prefill allocation spike first. No proven hardware ceiling or validated experimental daily profile. Use the supervised existing launcher only with headroom.

## Evidence index
- [00-EXECUTIVE-SUMMARY](reports/00-EXECUTIVE-SUMMARY.md)
- [01-IMPLEMENTATION-LOG](reports/01-IMPLEMENTATION-LOG.md)
- [02-BASELINE-AND-MEMORY](reports/02-BASELINE-AND-MEMORY.md)
- [03-COMPACTION-AND-RECOVERY](reports/03-COMPACTION-AND-RECOVERY.md)
- [04-METAL-TRANSFER-PROFILING](reports/04-METAL-TRANSFER-PROFILING.md)
- [05-METAL-BUFFER-REUSE](reports/05-METAL-BUFFER-REUSE.md)
- [06-BATCHED-TRANSFER-RESULTS](reports/06-BATCHED-TRANSFER-RESULTS.md)
- [07-EXPERT-CACHE-RESULTS](reports/07-EXPERT-CACHE-RESULTS.md)
- [08-PREFILL-OPTIMIZATION](reports/08-PREFILL-OPTIMIZATION.md)
- [09-MOE-INFINITY-ADAPTATION](reports/09-MOE-INFINITY-ADAPTATION.md)
- [10-LLM-IN-A-FLASH-ADAPTATION](reports/10-LLM-IN-A-FLASH-ADAPTATION.md)
- [11-ZIPMOE-FEASIBILITY](reports/11-ZIPMOE-FEASIBILITY.md)
- [12-COMPRESSION-RESULTS](reports/12-COMPRESSION-RESULTS.md)
- [13-SPECULATIVE-DECODING](reports/13-SPECULATIVE-DECODING.md)
- [14-REMAINING-DECODE-BOTTLENECKS](reports/14-REMAINING-DECODE-BOTTLENECKS.md)
- [15-32K-QUALIFICATION](reports/15-32K-QUALIFICATION.md)
- [16-64K-QUALIFICATION](reports/16-64K-QUALIFICATION.md)
- [17-QUALITY-AND-TOOL-VALIDATION](reports/17-QUALITY-AND-TOOL-VALIDATION.md)
- [18-REAL-PROJECT-VALIDATION](reports/18-REAL-PROJECT-VALIDATION.md)
- [19-ENDURANCE-RESULTS](reports/19-ENDURANCE-RESULTS.md)
- [20-FEASIBILITY-AND-LIMITS](reports/20-FEASIBILITY-AND-LIMITS.md)
- [21-RECOMMENDED-PROFILES](reports/21-RECOMMENDED-PROFILES.md)
- [22-REPRODUCTION-AND-ROLLBACK](reports/22-REPRODUCTION-AND-ROLLBACK.md)
- [23-REMAINING-PROBLEMS](reports/23-REMAINING-PROBLEMS.md)
