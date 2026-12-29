# Attribution and scope

This was an AI-assisted systems engineering project. Local contributions include integration and safety logic, recovery experiments, benchmark design, instrumentation, experimental patches and analysis. Upstream engines, model architecture, pretrained parameters, general tool framework and libraries belong to their respective authors.

| Dependency | Revision and evidence | Use and terms |
|---|---|---|
| [llama.cpp and ggml](https://github.com/ggml-org/llama.cpp/tree/b13759) | b13759 release source, pinned by archive hash | MIT, [full notice](licenses/llama.cpp.txt). Upstream context in patches. Native server, cache, Metal, sampling and MTP predate the local experiments. |
| [Strata](https://github.com/qoder3/Strata/tree/metal-v0.2.1) | metal-v0.2.1 experimental backend. Tools retained as the actual local snapshot. Exact per-file provenance beyond the release context is uncertain. | [MIT](work/strata/LICENSE) and [upstream credits](work/strata/THIRD_PARTY_NOTICES.md). Treat work/stratatools and preset vocabulary script as upstream, prepare_strata.py as local integration. |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) | @deepseek-ai/dsh 0.4.0-rc.1, installed package metadata and npm lock | MIT. Installed packages excluded. The experimental harness directory is local client code. |
| [Engram](https://github.com/Gentleman-Programming/engram) and [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | v3.9.0 and v0.13.0 | MIT according to saved repository metadata. External executables excluded. |
| [Splash](https://github.com/incoai/splash) | 1.9.3, 0f6074d4fb75d46f692ba410fe993916ae7b6cec | Apache-2.0 per release LICENSE, external evaluation only. |

[Models](archive/model-manifest.md) are referenced by metadata. [Research](docs/research-references.md) was consulted for ideas. No ZipMoE implementation is included. Zstandard, LZ4, FFmpeg, Apple frameworks and npm transitive dependencies are external and retain their respective terms. No blanket license or public release authorization is implied.
