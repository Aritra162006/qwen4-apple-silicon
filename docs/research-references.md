# Research decisions

The papers guided hypotheses. The measurements here come from this Mac. No paper's hardware results were reproduced.

| Source | Design question and compatibility | Decision and evidence |
|---|---|---|
| [MoE-Infinity](https://arxiv.org/abs/2401.14361) | Can activation history protect frequently needed experts? Routed IDs made demand replay possible. Request boundaries were missing. | Simulated prior, recency and online frequency. At 512 MiB the prior reached 23.82% hits versus 29.41% online frequency. Rejected naive successor prefetch after traffic grew. No learned predictor or request-level validation. [Experiment](../optimization-20261229-0314/reports/07-EXPERT-CACHE-RESULTS.md) |
| [LLM in a Flash](https://arxiv.org/abs/2312.11514) | Temporal windows and bundled reads might amortize storage latency. Here the router already identifies required expert spans. | Implemented optional duplicate sharing and range merging. Simulated reuse through trace replay. Rejected skipping demanded weights. No live read-coalescing gain measured. [Layout](../optimization-20261229-0314/reports/10-LLM-IN-A-FLASH-ADAPTATION.md) |
| [Fast Inference from Transformers via Speculative Decoding](https://arxiv.org/abs/2211.17192) | Draft several candidates and verify with the target. The installed backend supports MTP and separate drafts. | Tested actual width choices, including four and eight. Kept upstream verification. Deferred adaptive width. No simulator or distribution-equivalence claim. [Trials](../BENCHMARKS.md) |
| [ZipMoE](https://arxiv.org/abs/2601.21198) | Would lossless compression and cache affinity offset read costs? Packed IQ2 lacks the same BF16 exponent layout. | Measured whole-block codecs and estimated aligned storage. Best estimated saving about 0.2%. Rejected compressed tier. No affinity scheduling simulation or integrated test. [Results](../optimization-20261229-0314/reports/12-COMPRESSION-RESULTS.md) |
| [ZipMoE reference implementation](https://github.com/npnothard/ZipMoE-ICML26) | Inspected codec, planner and scheduler at revision 1d0a56af1bb08d4c26ff850f557e2db439ef93b5. CUDA placement assumptions differ from unified Metal storage. | Reference only. No code copied, ported or executed. Local sampling used system codec libraries. No scheduling result. Consult the project's LICENSE and NOTICE for its restrictions. [Inspection notes](../optimization-20261229-0314/reports/11-ZIPMOE-FEASIBILITY.md) |

See [dependency provenance](../THIRD_PARTY_NOTICES.md) for the runtime, agent and conversion tooling.
