# Outstanding issues • December 29

Keep both launchers unchanged. Continue the original plan before further tuning. Reserve the final move to ~/Documents/Local AI for the placement step. Preserve the current installation until the relocated copy has passed offline startup, tool execution, recovery and shutdown checks.

## Inference
- The best single short coding trial reached 17.38 tokens/s. Reaching 30 still requires a 73% increase. A larger speculative window reduced throughput and a 1.5 GiB cache triggered pressure. Keep memory protections enabled.
- Direct reads matter. With LLAMA_MOE_CACHE_DIRECT_IO=0, the 1 GiB cache and MTP 4 hit pressure level 2 during the first function. The guard stopped inference before a score could be recorded. Pressure recovered to 1. No speed or correctness claim for that trial.
- The incomplete buffered trace contains 5,411 distinct layer/expert pairs (4,735 MiB of tensor payload) even before completing one task. The trace reader excluded 404 incomplete bytes. A cumulative access set is not the simultaneous memory requirement. Disk reads and cache churn warrant profiling alongside compute, synchronization and transfer waits. They do not establish disk bandwidth as the sole limit.
- Strict JSON failed on the experimental Strata derivative. It stays outside agent tool execution. Switching to more aggressive quantization requires a new accuracy evaluation.
- Large populated prompts on the baseline still have long first-token latency. The 128K synthetic probe took 1,323 s to first token. The fast configuration has not been qualified for large populated contexts.

## Validation and packaging
- The short coding checks cover three JS functions. The additional 3,000 inputs are tests of these same functions. They cannot certify general accuracy or sustained multi-turn behavior.
- Until real project material is supplied, repository and animation work remains synthetic. Long live compaction and real-project verification remain open.
- Before moving, audit absolute paths including runtime.path, node.path, local.yml, work/packenv, local executable links and project/session path identities. Recheck offline operation and avoid importing retired project data.
- Initial prompt evaluation consumed 52.93 of 79.64 seconds in the live two-file test. Prefix reuse kept later evaluations under 3.5 s each. Shortening the initial prompt while retaining project constraints is a separate opportunity from improving decode speed.

## Session validation
- A 12,629-token test restored the session ID but the compactor produced an empty summary. The adapter now supplies bounded prior-task excerpts to the summary request. This preserved the identifier and pending work on the next 12,633-token test. That test also showed why merely asking a model to avoid tools is insufficient. It edited a disposable fixture on a recall turn. Explicit tool-free turns now remove tool descriptions, reject tool deltas and block the local tool endpoint.
- A separate 12,721-token fast-profile test reached memory pressure 2. The guard terminated the model without swap growth. Keep the production threshold at 75%. A 25% test threshold alone still triggered pressure. The reduced test server uses 8K, 512 MiB expert cache and no MTP. Repeated compaction during editing exhausted the five-step test limit, so forced compaction now applies only through recall. Do not extrapolate to sustained long sessions.
