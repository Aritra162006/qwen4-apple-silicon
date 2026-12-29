# Qwen4 on 16 GB Apple Silicon

**Archived · experimental · AI-assisted systems engineering**

Could an SSD-backed mixture-of-experts model support a responsive local coding assistant on a base Apple M4? I built a local agent around llama.cpp, profiled how it moved expert weights, and tested changes to the Metal transfer path. The agent could complete bounded tasks. Long prompts and recovery exposed limits that ruled out daily autonomous use.

| Workload | Measured result | Interpretation |
|---|---|---|
| Historical short coding suite | 5.81 → 17.01 tokens/s, best 17.38 | Three synthetic JS tasks, separate configurations |
| Audit short, 183 input tokens | 12.78 tokens/s | Mean of three 1 GiB cache trials |
| Audit 4K / 8K / 16K | 9.68 / 9.76 / 8.69 tokens/s | Populated prompts, 512 MiB cache |
| Audit 32K | **8.38 tokens/s**, 691.31 s to first token | Missed 35 tokens/s target |
| Audit 64K | Both attempts stopped under memory pressure | 25 tokens/s unqualified |
| Matched transfer test | **128.11 → 54.03 ms**, down 57.8% | Median per 512 pieces, full B6 inference unverified |

[Engineering case study](docs/engineering-case-study.md) · [Architecture](docs/architecture.md) · [Charts and methodology](docs/benchmarks.md) · [Restore the environment](archive/reconstruction-guide.md)

## Why this machine was challenging

The M4 MacBook Pro has 10 CPU cores, a Metal GPU and 16 GiB of unified memory. The two Ora 2.6 bpw GGUF shards for Qwen4-35B-A3B occupy 23.39 GB. Routing activates eight of 256 experts per main layer, but the next token can select a different set. Keeping frequently used weights close to the GPU and loading misses from storage made execution possible. The 2.6 label describes a quantization profile. Large tables and mixed formats affect total size.

## What I worked on

- **Local coding agent.** Integrated DeepSeek Harness with a loopback proxy, sandboxed project copies, symbol retrieval, checkpoints, explicit tool limits and supervised server startup. Added template-aware budgets and a separate experimental recovery journal.
- **Profiling.** Instrumented llama.cpp b13759 to compare reader waits, upload, draft and decode scopes. Built a populated-context ladder, pressure monitoring and offline replay of expert demand.
- **Experimental backend.** Added persistent Metal staging, grouped submissions and a checked direct path into shared bank memory. Implemented reader scheduling and optional deduplication and range merging. Live benefits remain unknown.

The upstream runtime supplies Qwen execution, MoE caching, Metal kernels and speculative decoding. [Attribution and notices](THIRD_PARTY_NOTICES.md) separate dependencies from local changes.

## What the experiments showed

![Median batch transfer time](assets/transfer.svg)

The [matched test](optimization-20261229-0314/tests/matched.cpp) rotated four modes over identical synthetic selections of real projection bytes. Reuse reached 92.68 ms and batching 84.41 ms. All 8,192 pieces matched independent rereads. A staging race in an earlier build had corrupted output. The corrected candidate hit pressure during prefill, leaving full-model correctness and throughput open.

On the short suite, four-token MTP beat width eight. The best trial passed 11 assertions and additional deterministic checks on those same functions. Its small lead over 17.01 could reflect noise. The suite cannot establish general accuracy, a causal gain from any single setting or performance on long prompts.

At 32,875 input tokens, prefill alone took over eleven minutes. An earlier disk-backed 64K recall probe reached about 3.34 tokens/s for only 18 intervals. Repeated prompts benefited from prefix reuse. Fresh large requests still had to pay for their input. Naive prefetch increased simulated traffic and sampled lossless compression saved at most about 0.2% after estimated overhead.

The real Harness completed three compactions and one resume with a simulated provider. Live single-resume completion, full-window recovery, sustained operation and unsupervised coding remain unqualified.

## Inspect without a model

```sh
python3 -B scripts/verify.py
python3 -B scripts/charts.py
(cd optimization-20261229-0314/harness && python3 -B test_phase.py)
```

Start with the [audit](audit-20261229-0210/MASTER-AUDIT.md), [24 engineering reports](optimization-20261229-0314/MASTER-RESULTS.md), [B6 patch](optimization-20261229-0314/patches/B6.patch) and [research notes](docs/research-references.md). Historical plans, launch instructions and handoffs describe earlier decisions. The [archive record](archive/final-state.md) supersedes them.

## Decision

I ended development because the measured speed, first-token delay and reliability fell short of the interactive workflow I wanted. Another round of optimization would have required substantial time just to qualify the candidate. The experiments left the original configuration unchanged. This repository contains source and evidence, with models and runtime installations excluded.

[Rights and licensing](LICENSE)
