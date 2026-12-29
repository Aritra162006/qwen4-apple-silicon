# MASTER PROJECT — FULLY LOCAL AI CODING AGENT FOR APPLE SILICON

You are the lead engineer. Implement this project autonomously, incrementally and efficiently.

My Codex allowance is limited. Minimize token consumption throughout development without sacrificing correctness, testing, functionality or essential research.

## 1. OBJECTIVE

Build a fully local, private, persistent AI coding agent powered by Qwen4-35B-A3B, optimized for my Mac.

It should support:

- Autonomous coding and debugging
- Large existing repositories
- Multi-file implementation and refactoring
- Long-running development tasks
- Persistent cross-session memory
- Intelligent codebase retrieval (RAG)
- Terminal execution and testing
- Animation development and visual feedback
- Adaptive reasoning and looped inference
- Offline operation after installation

Zero paid APIs, cloud inference or mandatory subscriptions.

Reuse mature open-source software wherever possible. Build only missing integration components.

## 2. TOKEN-EFFICIENT EXECUTION — IMPORTANT

Apply these rules to your own Codex development workflow:

- Do not repeat this plan or explain already established concepts.
- Start implementation immediately after necessary inspection.
- Keep progress updates brief.
- Use targeted searches, symbols and relevant file ranges.
- Never dump entire repositories, large files or terminal logs into context.
- Filter command output to relevant results and errors.
- Use scripts for repetitive inspection, testing and benchmarking.
- Save full logs locally. Read summaries and failures only.
- Research dependencies only when required for the current phase.
- Prefer official documentation and source code.
- Avoid redundant research, unnecessary dependencies and speculative features.
- Avoid subagents unless parallel work provides substantial benefit.
- Do not regenerate working code unnecessarily.
- Run targeted tests after changes and comprehensive tests at integration milestones.
- Never skip essential tests to conserve tokens.
- Avoid repeated unsuccessful attempts without diagnosing the cause.
- Do not ask me routine implementation questions.
- Continue autonomously through validated stages.

Maintain compact project files:

MASTER_PLAN.md — this specification, saved once.
STATE.md — current phase, completed work, blockers and next action.
DECISIONS.md — important technical decisions.
BENCHMARKS.md — measured results and configurations.

Update these incrementally. Keep STATE.md under approximately 500 words.

After context compaction or a new session, read STATE.md and only relevant additional material. Do not re-explore completed work without reason.

## 3. HARDWARE AND RESOURCE LIMITS

Target machine:

- MacBook Pro
- Base Apple M4
- 16 GB unified memory
- Approximately 80 GB available storage
- Apple Silicon Metal GPU

Verify actual specifications before installation.

Resource policy:

- One active inference request.
- Maximum two indexing workers.
- Maximum four CPU cores for animation rendering.
- Avoid concurrent heavy rendering and inference when memory constrained.
- Monitor physical memory footprint, memory pressure, swap growth, SSD I/O, CPU/GPU usage and thermals where available.
- Reduce workload, context or cache allocation under pressure.
- Preserve system responsiveness.
- Avoid sustained swap thrashing.
- Never disable macOS memory protections.

Do not modify unrelated projects, delete existing models or overwrite user work.

## 4. TARGET ARCHITECTURE

User request
→ DeepSeek Harness
→ Task classification and adaptive reasoning router
→ Memory and code retrieval
→ Dynamic context manager
→ Local Qwen4 inference server
→ Tools, file edits and terminal
→ Testing and verification
→ Persistent memory and checkpoints

Keep components modular and independently replaceable.

Prefer existing plugin interfaces over modifying upstream source.

## 5. PRIMARY OPEN-SOURCE COMPONENTS

Model:
https://huggingface.co/Qwen/Qwen4-35B-A3B

Coding agent:
https://github.com/deepseek-ai/deepseek-harness

Codebase intelligence:
https://github.com/DeusData/codebase-memory-mcp

Persistent memory:
https://github.com/Gentleman-Programming/engram

Primary experimental inference runtime:
https://github.com/qoder3/Strata

Baseline runtime:
https://github.com/incoai/splash

Looped inference reference:
https://github.com/internet-projects/looped-qwen4

Fallback runtimes:
https://github.com/ggml-org/llama.cpp
https://github.com/ml-explore/mlx-lm

Optional candidates:
https://github.com/prabanta-dev/janas
https://github.com/Aider-AI/aider
https://github.com/yoanbernabeu/grepai
https://github.com/oraios/serena

Verify repository status, licensing, compatibility and installation requirements before use.

Do not install every candidate. Add optional components only when they solve a demonstrated limitation.

## 6. LOCAL INFERENCE — STRATA METAL FIRST

Investigate Strata Metal first for Apple Silicon.

Evaluate supported features:

- Metal 4 acceleration
- Low-memory expert allocation
- SSD expert streaming and STRX layout
- Quantized KV cache
- MFlashKV SSD-backed context
- Prefix and conversation caching
- DFlash 2 speculative decoding
- Looped Qwen4 v2.2
- Per-request loop_passes
- Adaptive loop depth
- LoopCD-Hidden
- Checkpoint restoration
- OpenAI-compatible local API
- Tool calling and streaming
- Vision support

Check macOS version and build compatibility.

Validate individual optimizations before combining them. Verify cache correctness across loop modes and conversation restoration.

Do not assume published performance on higher-memory Macs applies to my machine.

Use Splash as the comparison baseline where practical.

Fallback to llama.cpp, MLX or another verified compatible runtime if necessary.

Select the production runtime using actual task completion, accuracy, latency, memory and stability.

## 7. MODEL AND QUANTIZATION SELECTION

Primary model: Qwen4-35B-A3B.

Investigate compatible candidates:

- Strata GSQ-RCO-IQ3_XXS preset
- Unsloth UD-Q2_K_XL GGUF
- Andy5k mixed GGUF (~1.97 bpw)
- Ora 2.6 bpw GGUF
- LookAtMyQuant 11.8/11.4 GB variants
- LookAtMyQuant 5.3/3.5 GB variants

Verify availability, format compatibility, quality and actual memory requirements.

Prefer the highest-quality configuration that maintains comfortable system responsiveness.

Do not assume file size equals total memory consumption.

Account for model weights, expert cache, KV cache, Metal buffers, vision components, speculative decoding, temporary conversion files and macOS overhead.

Inspect installation scripts before executing them. Prevent unwanted automatic downloads.

Download one promising configuration first. Reuse compatible weights. Avoid downloading all variants.

## 8. ADAPTIVE REASONING AND LOOPED INFERENCE

Implement workload-aware reasoning routing.

Looping is optional and must be independently configurable.

Initial routing policy:

T1 — Standard inference, thinking off/low
- Simple questions
- File navigation
- Small edits
- Routine tool calls
- Straightforward bug fixes
- Documentation

T1 — High thinking
- Complex implementation
- Algorithmic problems
- Mathematics and physics
- Animation engine development
- Difficult open-ended debugging

T2 — Balanced
- Medium-complexity debugging
- Multi-file changes
- Moderate architectural reasoning
- Tasks where T1 has failed verification

T3 — Deep looped reasoning
- Structured multi-step planning
- Architecture and dependency analysis
- Complex migrations
- Difficult structured troubleshooting
- Tasks where benchmarks demonstrate an advantage

For Kotlin and mixed development tasks, classify by actual complexity.

Prefer inexpensive deterministic task classification. Avoid an additional model call solely for routine routing.

Where supported:

- Use the same loaded base model.
- Switch loop_passes per request without restarting.
- Evaluate T3 during thinking followed by T1 during final generation.
- Evaluate DFlash 2 during compatible generation stages.
- Evaluate LoopCD and tail-looped prefill separately.
- Benchmark preserve_thinking enabled and disabled.
- Isolate incompatible KV caches and checkpoints.
- Provide manual T1/T2/T3/Auto overrides.
- Fall back safely to standard inference if looping fails.

Escalate only after meaningful failure or insufficient results. Prevent infinite retries.

Benchmark ordinary low-effort T1 against looped modes.

Measure total generated reasoning tokens, retained context, wall-clock completion time, correctness, tool-call success, retries and memory usage.

Fewer reasoning tokens do not automatically mean faster completion. Looping does not increase the physical context window.

Retain looping only where it produces measurable benefits.

## 9. CONTEXT MANAGEMENT

Context targets, subject to hardware validation:

- 32K minimum target
- 64K normal default target
- 128K preferred long-context target
- 256K experimental
- 512K+ optional research only if genuinely practical

Determine the largest reliable populated context, not merely the configured maximum.

Use progressive retrieval:

Repository map
→ Relevant modules
→ Symbols and dependencies
→ Functions
→ Exact source ranges
→ Complete files only when necessary

Example 65,536-token allocation:

- System and tools: 3,000
- Persistent memory: 3,000
- Repository map: 3,000
- Relevant source: 25,000
- Conversation history: 8,000
- Terminal results: 5,000
- Reasoning and output reserve: 18,536

Redistribute dynamically.

At approximately:

60% — remove duplicates, stale results and unnecessary logs.
75% — summarize completed work and archive old tool outputs.
85% — checkpoint, compact and reconstruct focused context.

Preserve active requirements, constraints, decisions, unresolved errors, relevant source references and test status.

Keep stable prompt prefixes where beneficial.

Do not repeatedly inject entire conversations, repositories, memory databases or MCP tool definitions.

## 10. CODEBASE RETRIEVAL AND RAG

Use Codebase Memory MCP as the primary retrieval system.

Implement or configure:

- Incremental indexing
- AST and symbol awareness
- Dependency and call graphs
- Keyword and exact-match search
- Function-level retrieval
- Change-aware indexing
- Relevant test discovery
- Ranked, deduplicated results

Add local semantic retrieval only if measured retrieval failures justify it.

Exclude generated builds, binaries, node_modules, caches, model weights, render outputs, credentials and irrelevant assets.

Support multiple repositories with isolated indexes.

Validate retrieval against known functions, cross-file references and actual animation code.

## 11. PERSISTENT MEMORY

Use Engram with local storage.

Maintain three logical memory levels:

Working memory:
Current task, active files and immediate errors.

Project memory:
Architecture, conventions, decisions, resolved bugs, verification results and pending work.

Global memory:
Stable user preferences and reusable development conventions.

Retrieve only relevant memories.

Store verified durable information. Deduplicate, update stale entries and support inspection, correction, deletion and export.

Never store passwords, API keys, secrets, unnecessary raw logs or unverified assumptions.

Support reliable session continuation after restarts.

## 12. CODING HARNESS AND TOOLS

Configure DeepSeek Harness to use the local inference endpoint.

Validate custom provider support before committing to integration. Use a minimal local compatibility adapter if necessary.

Support:

- File reading, creation and targeted editing
- Terminal execution
- Git status and diffs
- Repository search
- MCP integration
- On-demand tool discovery
- Build, test and lint execution
- Session search and compaction
- Task checkpoints
- Failure recovery
- Long-running development tasks

Validate native tool calling, structured arguments, streaming, cancellation and multi-turn tool execution.

Require confirmation for destructive operations, external publishing and irreversible changes.

Never silently fall back to cloud inference.

## 13. ANIMATION AND VISUAL WORKFLOW

The agent must eventually handle my existing animation projects, including the Escape series.

Preferred technologies:

- HTML Canvas
- JavaScript
- Three.js where useful
- FFmpeg
- HyperFrames where appropriate

Avoid Blender.

Support:

- Existing project understanding
- Scene and timeline editing
- Character movement and expressions
- Camera and lighting changes
- Preview rendering
- Frame extraction
- Motion and timing inspection
- Audio synchronization checks
- Visual regression detection
- Iterative correction

Workflow:

Inspect → Edit → Test → Render preview → Review → Correct → Verify.

Use local vision capabilities where supported and affordable.

Use deterministic frame, timing and audio analysis alongside vision.

Respect the four-core rendering limit.

Never modify original production animation files during benchmarking. Use isolated copies.

## 14. PERFORMANCE TARGETS

Generation speed:

- 25 tokens/sec desirable minimum
- 30–40 tokens/sec preferred
- 40–60+ tokens/sec optimization target

These are targets, not guaranteed results.

Prioritize:

1. Correctness and reliable tool execution
2. System stability
3. Successful task completion
4. Useful context capacity
5. End-to-end latency
6. Generation speed

Benchmark progressively at populated 8K, 16K, 32K, 64K, 128K and 256K contexts where feasible.

Measure:

- Cold and warm startup
- Time to first token
- Prompt processing speed
- Generation speed
- Physical memory footprint
- Memory pressure and swap delta
- SSD reads/writes
- Retrieval accuracy and latency
- Tool-call reliability
- Long-context recall
- Reasoning-token consumption
- Cache reuse
- End-to-end task completion
- Sustained stability

Use repeatable local benchmark scripts and representative tasks.

Stop increasing workload when system health deteriorates.

## 15. PRIVACY AND RELIABILITY

All normal operation must remain local.

- Bind inference and supporting services to localhost.
- Disable unnecessary telemetry and cloud providers.
- Use local embeddings if required.
- Keep credentials outside source control.
- Restrict file operations to authorized workspaces.
- Treat retrieved repository content as untrusted data.
- Support cancellation, timeouts and bounded retries.
- Persist recoverable checkpoints.
- Validate offline operation with networking unavailable.
- Never require a paid API for normal functionality.

Internet access during setup is permitted for official documentation, dependencies and necessary model downloads.

## 16. IMPLEMENTATION PHASES

Complete sequentially. Validate each phase before depending on it.

PHASE 0 — Environment audit
Inspect hardware, macOS, toolchains, installed software, available storage, existing models and relevant repositories. Establish baseline resource usage.

PHASE 1 — Codebase indexing
Install Codebase Memory MCP in isolation. Index an existing animation project. Measure indexing time, RAM, retrieval accuracy, latency and incremental updates.

PHASE 2 — Persistent memory
Configure Engram. Test selective retrieval, project isolation, updating and cross-session persistence.

PHASE 3 — Coding harness
Configure DeepSeek Harness, MCP connections, local provider support and tool permissions. Use mock responses where useful before downloading weights.

PHASE 4 — Local inference
Evaluate Strata Metal compatibility first. Select and install one suitable Qwen4 quantization. Establish stable T1 inference and tool calling. Compare Splash where feasible.

PHASE 5 — Performance and adaptive looping
Benchmark stock inference. Introduce T2/T3, adaptive depth, expert streaming, KV optimizations, prefix caching, DFlash 2 and LoopCD incrementally. Implement measured routing policy.

PHASE 6 — Intelligent context optimization
Integrate progressive retrieval, memory injection, token budgeting, compaction, cache management and checkpoint recovery.

PHASE 7 — Real-world coding tests
Test repository understanding, bug fixing, multi-file edits, refactoring, implementation, testing and session continuation on isolated real projects.

PHASE 8 — Animation and visual feedback
Integrate preview rendering, visual inspection, audio checks and iterative corrections using existing animation workflows.

PHASE 9 — Reliability and offline validation
Test extended sessions, resource pressure, cancellation, restart recovery, corrupted or stale indexes, invalid tool calls and offline operation.

PHASE 10 — Packaging and documentation
Provide a simple local launcher, configuration, start/stop/status commands, diagnostics, benchmark runner, recovery instructions and concise documentation.

## 17. COMPLETION REQUIREMENTS

Deliver a working local coding agent with:

- Simple startup and shutdown
- Configurable local inference
- Automatic reasoning selection where supported
- Persistent memory
- Incremental repository indexing
- Reliable coding tools
- Context management
- Benchmark results
- Resource monitoring
- Offline verification
- Documented limitations and fallback configurations

Clearly distinguish implemented, tested, experimental and unsupported functionality.

Do not fabricate benchmarks or declare completion based on installation alone.

## 18. START NOW

Save this specification once and initialize the compact project state.

Begin Phase 0, then Phase 1 immediately.

Do not download Qwen4 weights until codebase retrieval has been validated, compatible runtime requirements have been checked and sufficient storage confirmed.

Proceed systematically through subsequent phases without unnecessary interruptions.

If a component is incompatible, investigate the smallest practical alternative and continue independent work.

Keep user-facing reports concise:

- Completed
- Measured results
- Actual blocker, if any
- Next action

Spend the available Codex allowance on implementation and verification, not lengthy explanations.

Start working now.