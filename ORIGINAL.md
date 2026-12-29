# Local Mac agent • development build
Open **Local Agent.command** for a menu or run commands from this folder in Terminal with Node 24.23 and Homebrew Python 3.15 on PATH. No cloud credentials. Keep the installed work/harness, bin, data and runtime.path. The active llama-server is project-local. Keep work/llama13759 and the verified models. No login service.

```bash
./mac status
./mac start
./mac init demo "/absolute/source/path"
./mac ask demo "Explain the main entry point."
./mac resume demo "Write a small regression test."
./mac stop
```

Start requires both verified Ora shards. After an interrupted download, run `./mac download` once, with no other transfer active. This is the only setup command here that needs Internet. Never start a second download concurrently. `./validate.sh` starts the server, runs smoke tests, asks a read-only task in a synthetic fixture if those pass and stops the server.

## Projects
Use `./mac init demo "/absolute/source/path"` then `./mac ask demo "task"`. Edits stay in data/projects/demo/src. Source-only snapshot, no automatic sync or publish. Review manually. Hidden files, symlinks, dependencies, media, large files, likely secrets and common build output are omitted. This may prevent a full build. Select a module for repositories over 512 MiB. Inspect inputs before use, secret detection is heuristic. Sessions and tool results are local sensitive data persisted by Harness. Use trusted source. The terminal asks for explicit approval, runs inside the scratch tree with no network and times out at 90 seconds. `./mac shell demo 'node --version'` directly executes your own test in the copy. Use Ctrl-C to interrupt a run. Resume reopens the last session in that project. Source changes are reindexed on ask and graph lookup.

Engram stores each project's observations in a separate state-src/memory. Use `./mac memory demo search FPS --project localproject`, `./mac memory demo export backup.json --project localproject` or `./mac memory demo delete ID`. Review any model-written notes. Use mem_update with expected_project localproject for corrections. Never enter secrets. Keep session directories private.

## Tests and recovery
`./mac test` runs Engram and mock integration with inference stopped. `./mac benchmark` needs the supervised server. `./mac preview` generates a synthetic timing strip with inference stopped. A local MP4 path after preview checks sampled movement and audio end offset. See logs/runtime, logs/health (Unix time, model, pressure, swap MiB, RSS KiB, CPU %, then physical footprint, read and write bytes on recent runs), logs/measure.jsonl. Graph integrity is checked at task entry. Use `./mac reindex demo` for a manual rebuild into a separate directory. Previous copies are retained.

The default Harness budget is 16K. Separate uncached recall tests reached 128K with the disk KV option. Expect very slow prefill there. MODE=auto, T1, T2 or T3 selects reasoning intent. Coding sessions map T2/T3 to T1 with thinking requested. The separate Metal experiment has real loop passes. No validated loop acceleration. One slot, no public listener. Avoid shared Macs since the underlying server accepts local clients without authentication. No protection against hostile local users. Keep copies disposable. Do not run untrusted scripts. See STATE.md for outstanding tests.


## Review and restore
Run `./mac changes demo` for changes since import, `./mac history demo` for private checkpoints and `./mac recover demo HASH` to extract a checkpoint into a separate recovered-HASH directory. Snapshots stay outside the model workspace. The test suite and unattended smoke checks use data/checks, separate from data/projects.

Use `./mac new demo` instead of import to start with only a README. `./mac sessions demo keyword` lists matching local session IDs. `SESSION=session-… ./mac resume demo "continue"` selects a prior session. No previous project data is loaded into a new project.

## Additional offline commands
- `./mac doctor` checks tool availability, disk space, download percentage and last write. It does not start inference.
- `./mac find demo ticks` shows symbol ranges and likely associated tests.
- `./mac prefs set style "Prefer short Kotlin examples"` sets a shared preference by topic. Repeat the topic to correct it. Use `./mac prefs search Kotlin`, `./mac prefs delete ID` (soft delete) or `./mac prefs export newfile.json`. Only matching preferences enter a task.
- `./mac reliability` exercises index recovery, context trimming, file filtering, shell restrictions, cancellation and restart. The cancellation test includes same-session restart. `./mac scale` measures retrieval with generated TypeScript. Run tests with inference stopped.
- `./mac compare before.mp4 after.mp4` compares two local clips up to five minutes each and saves thumbnails plus JSON under logs. RGB differences are sampled at 5 fps. First audible block within the first minute and audio end offsets are diagnostics, not proof of sync. `./mac preview` followed by `./mac compare` runs the synthetic control.

## Opt-in synthetic benchmarks
Stop the server first. Run `./mac contexts 32768` for one tier or `./mac contexts` for 16K through 128K. The ladder uses --kv-offload-dir from 64K and adds 1024 slots to each target. It can take over 40 minutes with heavy disk reads. A pressure warning stops the current server. Use `./mac status` and `./mac stop` after an interruption. Run `python3 benchmark_summary.py` for saved results without inference.

## Experimental Strata Metal
With the baseline stopped, use `./mac reason "Debug this expression ..."` or force a depth with `MODE=T2 ./mac reason "…"`. Auto selects T2 for debugging, refactoring or multi-file work and T3 for architecture, migrations or multi-step plans. Other prompts use T1. This is a standalone text experiment. No project data, tools or saved conversation. Thinking stays off. A failed loop can retry once on Metal T1. Use `./mac start` to return to ordinary coding. Keep work/packenv, work/ora-metal, work/strata and work/stratatools. Limit 2048 tokens including up to 192 output tokens.

Use `./mac reason --batch "Return only 42" "Debug this expression ..."` for up to eight independent prompts in one process. Each JSON line reports the actual depth, answer and truncation. Use `./mac reason --switch-test` for the five-request offline control, `./mac reason --compare` to compare fresh processes. Results in [BENCHMARKS.md](BENCHMARKS.md). The converted model failed the JS evaluation at every depth.

For opt-in same-task prefix reuse, run `LOCAL_PREFIX=1 ./mac ask demo "task"`. First request of each ask or resume disables reuse. Subsequent steps may reuse the matching prefix. Leave unset for baseline behavior. To reproduce the isolated three-prompt probe run `python3 prefix_probe.py` with the baseline running.

## Optional controls
- `LOCAL_OFFLINE=1 ./mac start` adds a macOS network sandbox to llama-server allowing its localhost port only. The supervisor stays outside that sandbox for health checks.
- `LOCAL_TOOLS=edit LOCAL_PREFIX=1 LOCAL_PRESERVE=0 ./mac ask demo "…"` advertises only read and edit for a focused task, permits same-task prefix reuse and drops prior-turn reasoning in the template. This limits advertised tools only. Use normal mode for graph queries, memory tools and test commands.
- `LOCAL_BUDGET=1 ./mac ask demo "…"` measures templated input locally, trims older results at the 60/75/85% bands and reserves output space in the 16K profile. At 85% it checkpoints source before continuing. If too little room remains, start a fresh focused ask. Durable session compaction remains with Harness.
- With a fresh supervised baseline, run `python3 preserve_probe.py`, `python3 budget_probe.py` or `python3 live_edit.py` one at a time. The live edit uses the real Harness against a fixture copy in data/checks. Its separate Node test checks results.

With inference stopped, `./mac sync-check` runs a two-pass synthetic JavaScript animation test and saves before/after MP4s and a report under logs. `./mac depth-check` runs isolated Metal comparisons. Pass thinking, prefill or reuse to select a single test. `./mac draft-check` checks the draft digest and runs two T1 structured-output tasks with and without DFlash. Metal benchmarks run under network denial. These settings leave ordinary sessions unchanged.

Run `./mac compact-check` with inference stopped to test Harness compaction and restart using simulated token usage and a local mock summary.

### Faster opt-in coding profile
With inference stopped, use `./mac fast`, then use ask/resume as usual. The server uses the same 16K Ora target, a 1 GiB Metal expert cache and four-token built-in prediction under the loopback sandbox. See logs/fast-runtime. Run `./mac stop` and then `./mac start` for the unchanged default. Stick with the default if memory pressure rises. Only synthetic short coding and native tool calling have been validated on fast.

Run `python3 speed_summary.py` for saved measurements. With the server stopped, `./mac speed-test cache1024-mtp4` reproduces the selected coding trial. Use `python3 speed_accuracy.py logs logs/speed-cache1024-mtp4-*` for sandboxed additional checks on saved functions.

[Documentation index](docs/README.md) • [Open bottlenecks](docs/problems.md)
