# Implementation decisions

Costs below are estimates. Implementation decisions describe experiment priorities only.

Technique | Existing | Missing | Fit | Mechanism | Effort | Extra memory | Measure | Decision
---|---|---|---|---|---|---|---|---
Request popularity | frequency promotion | request decay | good | avoid scan pollution | medium | 4 B per expert counter | misses by phase, wall time | implement replay
Trace prediction | successor replay | request similarity | conditional | hide misses | high | history + speculative slots | timely hits, wasted bytes | defer
Window | resident experts | exact in-flight sharing | good | coalesce duplicate demand | medium | slot references | avoided reads, waits | test
Bundling | separate preads | adjacent ranges | partial | fewer syscalls | medium | descriptors | latency, amplification | test contiguous only
Speculation | MTP | adaptive width | conditional | amortize verification | medium | existing draft KV if bounded | committed tokens per second | defer until stable
Exponent coding | IQ2 | BF16 field | incompatible | entropy reduction | high | scratch | layout | reject
Whole-block codecs | raw IQ2 | codec selection | possible | shrink reads | low | scratch + index | exact bytes, ratio, latency | implement sample
Dual cache | hot slots | compressed tier | conditional | expand residency | high | scratch and metadata | net resident bytes | defer
Affinity | parallel readers | cost-based queue | conditional | overlap decompression | high | pinned slots | stall time | defer

## Verification

[Speculative decoding](https://arxiv.org/pdf/2211.17192) accepts draft x with probability min(1, target(x)/draft(x)). At first rejection sample normalized positive target minus draft mass and discard later proposals. If all pass draw one extra target token. Apply the actual sampler transformations before taking ratios. For greedy qualification require target argmax agreement through first mismatch, emit target correction and restore KV and sampler state. This is a criterion, not a claim about stochastic MTP equivalence. Inspect b13759 common/speculative.cpp per-position and acceptance counters alongside server verification timing. Compare total cycle wall time divided by committed tokens including corrections, charging rejected expert traffic, draft work, verification and rollback. Width four has historical support only.
