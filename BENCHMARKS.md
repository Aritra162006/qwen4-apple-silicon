# Mac baseline
M4 Mac16,1 arm64 macOS 27.2.1, 10 CPU cores, 16 GiB, Xcode 27.3 with Metal. 33 GiB available initially. Pressure 1, swap used 1662.81 MiB, 86% idle. See logs/hardware.

Codebase Memory v0.13.0 on the retired isolated TS/TSX sample, watcher off, CBM_INDEX_SINGLE_THREAD=1 and CBM_WORKERS=2. First cli index 1.19 s, CLI max RSS 70,467,584 bytes (excludes daemon and workers), 566 nodes, 1970 edges, 13 unresolved calls. Exact symbols 5/5, median 434 ms including CLI startup. Cross-file lookup passed. Marker refresh 1.188 s, removed after restoration. Sample and raw project logs removed. Small sample only.

Engram 3.9.0 passed CLI save, cross-process search, project separation, MCP update, export and hard delete in temporary test storage.

The graph counted 19 files for 16 source files on disk. DeepSeek streamed mock passed actual graph response, native read/write/edit, invalid tool response and resume (original test logs removed). External read denied in separate shell. Existing Gemma 3 4B Q4_K_M plain arithmetic only, 4 completion tokens each, 0.394 / 0.225 s, TTFT 309 / 139 ms, no swap growth. Its template rejected Harness tools. No Qwen comparison inferred. Supervised startup and shutdown worked.
Synthetic FFmpeg timing strip, 5 s at 30 fps, 25 sampled frames, zero black or static pairs, silent track ends 8 ms early.

Fresh synthetic suite passed (logs/fresh-final, logs/blank). Two TypeScript files. Actual MCP-backed symbol lookup, verified snippet and one-hop callers. Streamed mock decisions exercised create, targeted edit, coordinated export/import change, malformed tool handling, resume and session search. Offline Node verified changed export. Prior checkpoint restored byte-for-byte to a separate directory. New blank project command tested only in data/checks. No Qwen task quality inferred.

## Synthetic checks • December 28
500 generated TS files with 3,250 declared symbols. Single worker setting. Cold rebuild including new cache configuration 1.726 s. One-file reindex 1.193 s. Five identifier-only prompts found all five correct source ranges and matching tests, median 445 ms including graph CLI and path ranking. Peak direct child RSS 78.5 MiB excludes daemon and worker tree. Swap delta 0 MiB. Small sample and predictable names. See logs/symbol-only. First run with filename hints 458 ms median.

Simulated invalid index recovered into a new checked directory. Active request lock rejected a concurrent invocation. Shell denied access to a real loopback listener and an external file. Synthetic sleep timed out. SIGINT during a stalled stream produced a Harness closed-handle warning, then the same session resumed on a replacement mock. These tests cover the wrapper, not a live model under pressure.

Video regression control matched itself. A 2.0–2.6 s blackout changed 3 of 25 sampled frames. Peak difference at 2.1 s. Detected known test impulses at 250 and 440 ms, using 10 ms blocks. See logs/compare.

## Live Ora • llama.cpp b13759
Both original shards verified SHA-256. Previous local 1f1e6cb rejected qwen4 tokenizer. New binary verified via release digest. Single slot, 16384 context, 4 threads, --cpu-moe, --lazy-mode on, no prompt cache, no warmup, Flash Attention auto-disabled. Model startup 15.18 s. 36-token arithmetic cold/warm TTFT 8.82/1.61 seconds, both correct. Native check(number=42) 1/1, 14.02 s TTFT, 5.72 tok/s. Single retrieval marker correct at 8,132 populated tokens with repeated padding, 78.48 s TTFT. See logs/smoke13759.

Three greedy one-shot JS tasks, 404 generated tokens. Runs 3/3, merge 3/3, bracket matching 5/5 under sandboxed Node. Respectively 5.82, 5.66, 5.98 generated tok/s, 9.46, 10.81, 10.18 s TTFT. Pressure 1 and zero swap growth, maximum sampled process RSS 4880 MiB (not total unified memory). Small synthetic tests, no general accuracy estimate. See logs/coding.

Live synthetic interruption of a 5K+ token Harness request returned in 0.106 s. No closed-handle or stream error on final run. The same saved session restored and returned the original random identifier after 731.238 s, including 701.88 s prompt evaluation of 5,502 tokens. The earlier 300 s timeout failed. Final test used 1200 s and overlapped background pack conversion during part of prefill. No second inference ran. See logs/runtime-recovery, logs/live-recovery, logs/cancelled.

## Context ladder, b13759
Uncached single request per tier, repeated blue padding with three synthetic markers. These are capacity probes, not representative repository workloads.

| Populated prompt tokens | Exact recall | TTFT (s) | Generation tokens/s | Peak sampled RSS MiB | Pressure | Swap delta MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 16,407 | 3/3 | 201.510 | 5.78 | 5284 | 1 | 0 |
| 32,791 | 3/3 | 380.205 | 5.77 | 5718 | 1 | -32 |
| 64K attempted | aborted | — | — | — | 2 | 0 |
| 65,559 (disk KV option) | 3/3 | 625.590 | 3.34 | 5632 | 1 | 0 |
| 131,095 (disk KV option) | 3/3 | 1323.452 | 2.87 | 5548 | 1 | 0 |

The guard stopped the 66,560-slot baseline on pressure warning at 65,427 processed tokens. No completed recall or validated 64K result for this profile. See logs/first-64k and logs/health-ladder. Retried using --kv-offload-dir. Process disk reads reached 23.37 GiB at 64K and 156.15 GiB at 128K. These runs used 19 generated tokens each. No causal claim from one run. See logs/live.jsonl, logs/context-65536 and logs/context-131072.

## Metal development probes
Original Ora is incompatible with the Strata native pack format. Separate Q8_0 gate/up conversion and BF16 compatibility pack tested. Pinned Looped adapter header 12–28, 4 mixers. The isolated 36-token arithmetic control returned 42 at T1, T2 and T3 with the same thinking-off prompt. Active depths confirmed by engine logs/probe-0-{2,3}. Three-token responses are too short for throughput comparisons. The resident second request crashed across modes. A separate longer synthetic JavaScript prompt also crashed in T2 even with a fresh process at both 64 and 128 prefill chunk sizes. No production switch. See logs/isolated-loops and logs/metal-128-crash.

### Metal after disabling expert-cache swaps
Crash reports placed the fault in the asynchronous expert adaptation worker. The --adapt-every 0 workaround left expert streaming and loop passes enabled. Same tests at T1, T2, T3 under --serve, one request per process, greedy decoding, ten-token ceiling. All three gave an incorrect JS value (expected 29). All three identified A B C D in order but missed the letters-only requirement. No tier gained an exact match over T1. Four of six outputs reached the cap. See logs/noadapt.

A single process under sandbox-exec with network denied loaded the T3 adapter in 3.661 s. All five requests completed, with zero prompt reuse, peak sampled process footprint 4045 MiB and zero swap growth. T1 arithmetic 42 before and after switching, T2 and T3 matched the isolated JS and dependency outputs respectively. T2 LoopCD omega 0.25 gave the same incorrect JS output. TTFT after startup 4.545, 8.071, 8.509, 4.592, 8.284 s in order. No measured improvement. See logs/switch-test and logs/switch-engine. These probes do not test tools or long sessions on Metal.

### Baseline prefix reuse
Single-slot llama.cpp, 554 input tokens per request, different suffixes. Cold 16.985 s TTFT, enabled reuse 422 tokens and 1.264 s TTFT, disabled warm control 0 reused and 12.850 s. All three exact, normal pressure and no swap growth. The fast request had no RSS sample. See logs/prefix and logs/prefix-engine. The mock Harness test checked the first step, nine follow-ups and a resumed task. Live multi-step coding speedup remains unmeasured.

Final network-denied CLI batch smoke test routed three synthetic JSON requests through T1, T2, T3 in one process. Only T2 returned bare valid JSON. T1 added code fences and T3 generated prose (129 tokens, 6.18 tok/s). Prompts varied by routing keyword, so this cannot rank depths. No tools were executed. See logs/batch-json.

## December 29 • synthetic Harness and context
The supervised llama-server ran under local-server.sb (loopback port 19372 only). The full DeepSeek Harness with read and edit advertised, prefix reuse after step one, previous reasoning disabled and T1 thinking off changed RATE from 24 to 30 in an isolated TypeScript fixture. The session recorded read then edit, with two returned tool results. The copy matched the expected bytes and a separate sandboxed Node process verified RATE, ticks, label and elapsed. 255.099 s total Harness time, no swap growth. Prompt evaluation took 221.666, 10.575 and 4.581 s for 2,617, 140 and 51 freshly evaluated tokens. The edit still spends most of its time on the first prompt. See logs/edit-result, logs/edit-run and logs/edit-runtime.

Prior reasoning retention on/off, one uncached call per mode with 256 repeated filler tokens in synthetic history. Both answered 48. 324 vs 62 input tokens, 13.094 vs 3.727 s TTFT. Cold/warm effects confound latency. The model did not generate fresh reasoning in this test. See logs/preserve-check.

Four local template/tokenizer probes with a large stale tool result, two recent responses and user requirements. Before → after pruning at bands 0/60/75/85 percent respectively, 336 → 336, 10,436 → 737, 12,736 → 417, 14,736 → 321. Latest failure retained and high-water checkpoint callback observed. This tests prompt preparation only. See logs/budget-result.

### Metal T3 controls • network denied
One greedy trial per setting under the pinned v0.2.1 engine. Times below exclude startup. All eight outputs matched their synthetic targets. Peak sampled physical process footprint 4284.5 MiB across these tests, no swap growth. See logs/depth-result and logs/depth-*.

| Probe | Control | Experimental |
|---|---|---|
| Arithmetic, low effort | Fixed T3 9.050 s | Phase-adaptive T3 then T1 8.867 s |
| 205-token filler, retrieve number | Full T3 TTFT 10.729 s | Tail 32 TTFT 5.816 s |
| Same T3 prefix, new suffix | No reuse 8.099 s TTFT | 128 tokens reused 4.075 s TTFT |

Both arithmetic runs produced 19 reasoning and 2 final tokens. Phase switching confirmed by the engine configuration and generated closing delimiter, without a per-layer trace. Tail setting keeps overlapping 128-token chunks at full depth. Later T1 and T3 requests after depth switches reused zero tokens. Conversation parking disabled on cache probes. Tiny single trials and warm OS cache cannot establish sustained benefit.

### Synthetic visual feedback
A copied JS bounce scene produced 60 frames at 30 fps. Frame-by-frame centroid tracking detected contact at frame 30. The first audible 10 ms block began at 1.18 s. Correcting the cue by measured lag and rendering again gave 1.00 s onset, with zero RGB difference on all 10 comparison samples. Deterministic fixture-specific correction, no model vision or real animation files. See logs/sync-result.

### DFlash 2 • Metal T1
Pinned draft SHA-256 5998c27230a728413d0011a3f9522ea9f856b1ccd8d7f078c4a3335b62ff008b. Generated the 85,611-token draft vocabulary from the local Ora pack. No second base model. Spec 8, block-input taps, confidence 0.35, MTP disabled. Network denied, one process per profile, two greedy requests per process.

| Strict JSON task | Stock tok/s | DFlash tok/s | Stock TTFT | DFlash TTFT | Accepted |
|---|---:|---:|---:|---:|---:|
| Array | 5.53 | 9.82 | 5.506 s | 4.572 s | 66/70 |
| Clip metadata | 6.29 | 7.53 | 8.659 s | 7.796 s | 25/34 |

Both profiles scored 0/2 strict JSON. Counts matched at 77 and 31 generated tokens including stop. Text equivalence unverified because the drafter was started separately after supplying its required vocabulary. Total request time excluding startup 32.687 vs 24.084 s, startup 3.644 vs 9.308 s. Peak sampled physical footprint 3766 vs 4266 MiB. No swap growth. See logs/df2-result and logs/df2-{stock,draft}. No speed claim for coding or llama.cpp.

DeepSeek Harness compaction test with mock usage of 13,000 prompt tokens. The real compaction plugin requested a summary containing the original reference. Its synthetic handoff marker persisted through two resume calls on the same session. See logs/compaction. No live summarization quality inferred.

## Ora speed trials • December 29
Same b13759, unmodified verified Ora 2.6 bpw, 16K, lazy PLE, CPU MoE placement, greedy, one slot, 4 threads, single sequential run per setting. Shared synthetic JavaScript suite from live.py. Client decode is the sum of completion tokens after each first token divided by total time after first token through stream end. TTFT is median. Reads are macOS process I/O deltas during decode. File cache state was uncontrolled. Historical baseline 5.81 tok/s and 10.178 s median TTFT.

| Expert cache | Prediction | tok/s | TTFT s | Three requests s | Decode reads GiB |
|---:|---|---:|---:|---:|---:|
| 0 | n-gram | 7.56 | 7.809 | 77.34 | 7.5 |
| 512 MiB | none | 9.95 | 2.378 | 50.14 | 25.5 |
| 512 MiB | DFlash2 4 | 10.16 | 2.398 | 48.63 | 43.1 |
| 0 | DFlash2 4 | 10.19 | 8.220 | 63.22 | 8.7 |
| 1 GiB | none | 11.64 | 2.463 | 43.65 | 14.5 |
| 1 GiB | DFlash2 7 | 11.34 | 2.520 | 44.89 | 33.9 |
| 0 | MTP 4 | 11.82 | 7.246 | 56.51 | 6.8 |
| 1 GiB | MTP 2 | 16.63 | 2.828 | 33.81 | 25.0 |
| 1 GiB | MTP 4 | 17.01 | 2.800 | 32.86 | 27.9 |
| 1 GiB | MTP 8 | 12.51 | 2.676 | 41.65 | 36.1 |

All completed profiles passed 11/11 and zero net swap growth was observed. Saved baseline and generated solutions each passed 1,000 extra inputs per function in sandboxed Node. These are 3,000 inputs across three functions, not independent coding tasks. MTP 4 with 1 GiB reproduced one baseline function verbatim. It accepted 323/388 draft tokens and peaked at 2,506 MiB sampled process footprint excluding system caches. Native check(number=42) passed in 6.054 s. The 1.5 GiB MTP 4 attempt stopped at pressure 2. The earlier 2 GiB cache-only attempt disconnected before scoring. Do not extrapolate to long contexts. The 30 tok/s goal needs another 1.76×. Reads alone do not identify the limiting resource.

Evidence in logs/speed-*/results, logs/speed-accuracy, logs/speed-tool, logs/speed-1536-run. The separate 411 MiB foobarbif Q8_0 DFlash2 GGUF draft in work was digest-verified (1e439e77bc50babc765e0797434f5b30856005e05d64ad2ce21759bc5409704a). The winning profile uses only the original Ora shards.

[Follow-up speed trials and live two-file editing](docs/speed.md) • best observed 17.38 tok/s, no promotion. [Outstanding issues](docs/problems.md).

## December 29 • actual agent animation repair
The local fast-profile Harness read the measured timing feedback and edited only the numeric cue in a copy of the generated bounce scene. The edit turn took 85.91 s. Frame 30 remained the impact point at 30 fps. Audio onset shifted from 1.18 s to 1.00 s. The second render had zero lag at 10 ms resolution and zero maximum sampled RGB difference. See logs/scene-13431d6f08/summary.json. No model vision or user project was involved.

### Live checkpoint and restart
First attempt at 12,629 tokens restored the ID of the session but returned an empty compaction summary. With bounded history injection the next summary retained both facts, but the model edited early. Added tool-free streaming enforcement. Under the new guard a 12,721-token fast-profile run and a separate 25% trigger run stopped at elevated memory pressure. No claim of stable full-window compaction.

On the synthetic-only 8K server with 512 MiB expert cache and MTP disabled, the first 4,323-token prompt completed in 135.22 s. The server was stopped and started. Automatic compaction generated one real summary. Identifier recall matched exactly in 163.23 s, same session, no tool use or changes to either file during recall. Forcing repeated compactions exhausted the test step limit during implementation. After a second restart and ordinary Harness settings, the same session implemented framesAt in 86.06 s. Node checked four inputs, existing functions and imports. main.ts was byte-identical. Logs under logs/history-a13957f582 and logs/continued-result. Steps verified across a recovery, not a single unattended pass.
