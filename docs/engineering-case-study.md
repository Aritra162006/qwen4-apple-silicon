# Why Running a 35B MoE Model on a 16 GB Apple M4 Was Harder Than Expected

The most useful number in this project was 44.85 milliseconds. It came from giving a proposed optimization an impossibly favorable assumption and asking whether that would be enough.

## A small active set on a large backing store

A sparse model suggests a tempting calculation. If roughly three billion parameters contribute to a position, could a laptop keep just that working set in memory? The [header inventory](../audit-20261229-0210/05-MEMORY-BUDGET.md) shows why the answer changes from position to position. Each of 40 main blocks chooses eight routed experts and uses a shared expert. Across the main blocks one position selects about 1.007 billion routed parameters. About 2.317 billion other main nonembedding parameters participate as well.

Each expert needs gate, up and down projections. The routed pool alone occupies 9,000 MiB. The uncached selection works out to roughly 281 MiB per main position before reuse. A lazy row table accounts for another 11.52 GB of backing data. Counting every stored element, including that table, gives 56.38 billion elements. That count, the model name and the active parameter estimate answer different questions.

Mapping the files lets macOS bring in pages on demand. Unified memory also lets a CPU reader write into eligible GPU-visible storage. The tradeoff is that the model, filesystem, driver, OS, draft context and coding tools all compete for the same memory. The [partial budget](benchmarks.md) estimates about 3,183 MiB of selected allocations at 32K. It omits enough working memory that subtracting it from 16 GiB would give a misleading estimate of free capacity.

## First experiments and misleading shortcuts

The original three-function JavaScript workload measured 5.81 generated tokens/s. With a 1 GiB expert cache and built-in multi-token prediction, width four reached 17.01. A minimum draft probability of 0.65 reached 17.38 in a later trial. Width eight managed 12.51. Proposing more tokens adds verification work, and a rejection can discard later candidates. These runs do not isolate the contribution of each configuration change.

The best short run passed 11 checks and 3,000 further inputs on the same three functions. Testing more inputs expands coverage within a function while leaving the variety of programming tasks unchanged. A later short audit averaged 12.78 on a different prompt. Comparing that mean with a selected historical maximum would mix workload and selection effects.

The thread sweep also resisted an easy explanation. Four, six, eight and ten inference threads produced 9.43, 9.38, 9.94 and 9.42 tokens/s. Batch threads stayed at four. With one ordered run per setting, the small lead at eight could not justify a new default. Additional CPU workers cannot remove a dependency on ready expert data.

## The price of a fresh prompt

During prefill the server processes many input positions before it can answer. During generation it advances through dependent outputs and may verify several drafts together. One repeated short prompt went from 5.26 to 0.35 seconds to first token. That is useful for stable prefixes. It says little about opening a new repository.

At 32,875 populated tokens the server processed about 47.6 input tokens/s. The first output arrived after 691.31 seconds. [Reconstructed prefill counters](../optimization-20261229-0314/results/prefill.jsonl) sum to 2,000,323 expert pread calls returning 1,088.85 GiB. Repeated ranges, buffering and caching separate returned bytes from physical SSD traffic. Estimating SSD wear from that number would be unjustified.

After the first token, 256 intervals averaged 119.339 ms each. The [profile](../audit-20261229-0210/speed-32-4-512-4-prof-1798491841.md) records 15,083 hits and 42,547 misses. About 26.2% of lookups hit. Different projection sizes also mean that a lookup fraction cannot substitute for a byte fraction.

## A budget before a rewrite

| Quantity | Milliseconds per generated token |
|---|---:|
| Target at 32K, 1000 / 35 | 28.57 |
| Target at 64K, 1000 / 25 | 40.00 |
| Observed 32K wall time | 119.339 |
| Inclusive expert upload | 74.493 |
| Host asynchronous tensor-set calls | 34.242 |
| Waiting for ready reads | 8.210 |

The host calls and ready waits sit inside the upload path. Worker times overlap, and a host call can enqueue GPU work that completes later. Adding the rows would double count time. Even if the entire upload scope vanished and everything else stayed fixed, **119.339 − 74.493 = 44.846 ms**, or roughly 22.3 tokens/s. That exceeds the 32K time budget by 16.28 ms. It even exceeds the 40 ms budget in numerical terms, although no 64K timing can be inferred from this run. This is a sensitivity calculation. Reordering work could change overlap and other costs.

## Changing the transfer path

The generic path stages data, creates a temporary source for a setter, and submits copies and signals. Many small operations made allocation and command overhead worth investigating. The [B6 patch](../optimization-20261229-0314/patches/B6.patch) retains reusable source slots, groups compatible copies into one submission and allows eligible reads directly into the shared destination. Q_CAN_DIRECT checks the Metal device, shared storage mode, mapped pointer, offset and remaining length. Overlapping writes require ordering.

A failed B3 run showed why synchronizing completed work alone is insufficient. A slot could wrap while a copy still existed only in a pending list. There was no submitted command to wait on. The producer overwrote bytes still needed by the queued copy. Recall failed and zero of 1,014 proposals were accepted. The revised code tracks pending slots, flushes before wrap and waits for submitted work before reuse. This is a lifetime problem spanning both the CPU queue and GPU execution. The original B3 executable was overwritten in a later rebuild. Its saved hash now equals B5.

The matched experiment used eight workers, chunks of 32 and four rotating trials per mode. Each paired trial selected the same 512 projection pieces. The generic mode issued 1,024 transfer and signal submissions, reuse issued 512, groups of 16 issued 32, and direct required zero for this transfer step. After completion, independent reads matched all 8,192 pieces, including 2,048 direct.

![Transfer measurements](../assets/transfer.svg)

Direct cut median batch time by 57.8%. It also omitted alignment padding, so the change includes some reduction in returned bytes. The test includes reads and fences, uses synthetic selections, and has no attention, router, sampling or model-wide dependency chain. The upload profile covers a different population of work. Multiplying 74.493 by 57.8% would assume the same selection distribution, overlap and costs without evidence.

## Can fewer reads solve it?

The historical trace mixed prefill, generation and tool phases. In a 1 GiB simulation, last-successor prefetch raised logical reads from 47.91 GiB under LRU to 109.06 GiB. In a separate held-out 512 MiB layer-local replay, online frequency achieved 29.41% hits versus 13.98% for LRU. That replay lacked real pinning and request boundaries. The deployed cache already included frequency promotion. A simulated advantage over simple LRU therefore says little about a production change.

The experimental reader can share identical spans and combine nearby reads under constraints. Adjacent expert IDs alone do not establish adjacency across all projections. Extra bytes and scattering can erase the savings from fewer calls. Live impact remains unknown.

Another possibility was fitting more data in the cache. On 60 sampled projection blocks, all 180 codec combinations reconstructed exactly. Packed IQ2 payloads left little redundancy. Byte transposition plus Zstandard gave a stored/raw estimate of 0.99803 including alignment and index cost. Reconstructing the sample took about 40 ms versus an estimated 5.36 ms for raw reads. A second compressed tier added complexity with little capacity upside.

## What made this an agent problem

A slow request can still be useful if work survives an interruption. The agent counted templated messages, reserved output space and limited tool context. One bug appeared when a summary request arrived with a pending tool result. The candidate now reconciles results before summarizing. It records tool intent before forwarding, commits journal updates atomically and blocks unresolved external effects. A crash after an edit needs reconciliation before another attempt, or an edit could run twice.

The [protocol test](../optimization-20261229-0314/tests/protocol.py) drove the actual Harness through three reads, three compactions and a tool-free resume with a fixture provider. It tested ordering. It could not establish whether Qwen preserves constraints through a summary. Earlier reduced live recovery needed another resume. Full-window compaction failed during prefill. Long-session endurance remains unknown.

## The stopping decision

Both populated 64K attempts hit pressure level 2. Even a reduced B6 attempt with a 256 MiB cache, 4K slot and drafting disabled stopped after 13 prefill tokens. Swap did not have to grow for the guard to intervene. This evidence cannot identify one failing allocation or prove a hardware ceiling.

The next credible result would have required stable headroom, paired full-model runs, output comparison and long recovery tests. Even a favorable result on transfers would leave a large latency gap. I ended the project because that investment no longer made sense for my interactive coding workflow. The reusable outcome is a way to measure the gap, test an isolated change and recognize when the original goal remains out of reach.
