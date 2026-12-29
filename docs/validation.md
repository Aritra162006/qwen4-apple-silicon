# Synthetic acceptance tests

Keep inference stopped when starting these commands. Each live test creates a new fixture under data/checks, owns its temporary local server, and leaves a private report under logs. Do not run them concurrently. On interruption use ./mac status and ./mac stop before starting another test.

| Command | Coverage |
|---|---|
| `./mac test` | Selective memory, bounded handoff excerpts, mock graph tools, edits, checkpoint extraction and resume |
| `./mac compact-check` | Harness summary request and persistence with simulated usage |
| `./mac reliability` | Broken indexes, input filtering, offline shell restrictions, interruption and restart |
| `./mac scene-check` | Real agent edit based on measured sound and frame timing, followed by a verification render |
| `./mac history-check` | Populated long input, real summary, server restart, identifier recall and function implementation |

The live checks use a local read/edit tool list, the installed Harness, guided prefix reuse, local template measurement and a sandboxed local server. These are optional acceptance tests. They can take several minutes and generate substantial reads. Use `./mac doctor` for installation checks without inference. The Terminal launcher offers F for the optional fast server and B to read saved speed results without generating tokens.

## Recovery scope
On resume, the adapter can supply the compactor with bounded excerpts from the last three user tasks in the selected project session. The helper reads only the selected archive, skips likely sensitive tasks, excludes injected context and truncates long requests to the beginning and end. It does not send the excerpts on ordinary generation requests. The middle of long instructions can still be omitted. Keep important decisions in project memory and verify summaries against the original session before acting on uncertain requirements.

## Limits
The scene check sends timing measurements to the model. It verifies a numeric edit before rerendering the copied JavaScript fixture. The visual checks measure object position and sample video differences. They do not test a vision model. Real project quality, multi-hour stability and production animation workflows remain unverified.

The live history test generates work/history-check.yml from the current local.yml with an 8K window, a 50% compaction trigger and 192 quoted tokens. The launcher uses it only for the generated history test path with LOCAL_HISTORY_CHECK=1. The history test uses a 512 MiB expert cache without MTP. After recall it restores the standard Harness settings for the edit step to prevent repeated compaction. Both ordinary profiles keep the original 75% threshold. The test stops the server after the initial request, cold-starts another, verifies a saved compaction event and checks the files before authorizing edits. To force a tool-free reply use `LOCAL_TOOLS=none ./mac ask demo "…"` or the same switch on resume. This controls the model's tool actions. Normal local context retrieval and session bookkeeping still run.
