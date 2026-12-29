# STATE — optimization-20261229-0314

- **Phase:** Implementation complete through B5 (`M1–M6` + `M5` direct-to-bank + `Q_POLICY`/`Q_HALF_LIFE` + Phase 1 harness tests). Live end-to-end `llama-server` runs paused strictly by macOS memory pressure guard (`kern.memorystatus_vm_pressure_level: 2`, swap `1224 MiB` with Docker VM/Brave/ChatGPT/Codex/IDE active).
- **Completed:**
  - Diagnosed & fixed B3 slot-overwrite race (`in_pending` bitmask flush before recycle + fallback `busy` reset).
  - Verified Apple M4 Metal `copyFromBuffer` accepts 1/2-byte unaligned offsets/sizes under `MTL_DEBUG_LAYER=1` (`UNALIGNED_COPY EXACT_MATCH`, `MULTI_COPY_SAME_SLOT EXACT_MATCH`, `SLOT_WRAP_256 EXACT_MATCH`, `Q_POLL_OK`, `ALL_TESTS_PASSED`).
  - Implemented **M5 `Q_DIRECT=1`**: verified `ggml-metal` allocates expert banks & `slot_map` as `MTLResourceStorageModeShared` (`newBufferWithBytesNoCopy`) and APFS `F_NOCACHE` `pread()` writes unaligned offsets directly into them byte-for-byte exact (16/16).
  - 5-trial real-GGUF 152.62 MiB benchmark (`results/m5_matrix.jsonl`): B1 **123.091 ms** → B3 `batch=1` **79.533 ms** → B3 `batch=16` **70.483 ms** → B4 `Q_DIRECT=1` **46.543 ms** → B5 `+slot_map memcpy` **46.240 ms** (**2.66× faster, 0 cmd bufs, −64 MiB unified memory**).
  - Trace analysis on `logs/speed-adaptive-1798486660/trace.mct`: `M6 gap≥1` rejected (+8.14% read amp); `MoE-Infinity` sweep shows `lfu` +4.02 pp at 512 MiB and `crf16` +1.71 pp at 1024 MiB → implemented `Q_POLICY=lfu` and `Q_HALF_LIFE=N` in B5.
  - Verified `M7` prefill reads **8.31 GiB / 256-token record** (`1,088.85 GiB` / 131 records at 32K) — raising `-b`/`-ub` to `512`–`1024` cuts passes 2×–4×.
  - Re-verified `harness/test_phase.py` (**2/2 OK**).
  - Rebuilt **B3**, **B4**, **B5** cleanly (B5: zero warnings) and saved diffs in `patches/`.
- **Blockers:** Background apps keep `kern.memorystatus_vm_pressure_level` at `1–2`, tripping `bench.py` resource gate `(2, 1224.0)` at `llama-server` startup. Never bypass guard or kill user apps.
- **Exact Next Action (once background apps close and pressure = 1):**
  1. Run paired live `B1` vs `B3 (batch=16)` vs `B5 (Q_DIRECT=1, Q_PROF=1)` on `0-4-512-4-off-tiny` (and `Q_POLICY=lfu` at 512 MiB, `Q_HALF_LIFE=16` at 1024 MiB).
  2. Run `B5` with `Q_DIRECT=1` and `-b 512 -ub 512` / `-b 1024 -ub 1024` on populated 4K/8K/16K/32K to validate M7 prefill speedup and compute-buffer RAM.
  3. Run live Phase 1 Harness compaction/recovery check (`LOCAL_CHECK=1`) and quality/tool regression suite before any promotion.

## 14:08 continuation
The workspace changed during the pause. The 04:00 source already contains an in_pending fix. Running build.sh B3 against this tree replaced the B3 binary with B5 (same SHA). Use B5 with Q_DIRECT disabled for a pooled run. Preserve the 04:02 notes as historical. At 54% pressure indicator, level 1, avoid repeating failed 512 launches. Test reduced 256 MiB / 4K with the original guard.

B5 256 MTP4 hit pressure 2 after startup (no swap growth). B6 built with tensor bounds, device and overlap checks. Metal debug tests passed. Four paired projection trials passed with direct median 54.03 ms vs 128.11 ms generic. Three real Harness compactions and one resume passed with synthetic provider only. Pressure indicator improved 54 to 59%, compressor decreased ~232 MiB. Isolate MTP memory with one no-draft diagnostic.

## Latest checkpoint
B6 no-draft 4K/256 stopped at pressure 2 after 13 prompt tokens, swap unchanged. No further model launch under these conditions. tests/check.py verified patch replay and generated runner syntax. Three compactions and one tool-free resume passed only with the real Harness plus fixture provider. No production promotion. MASTER-RESULTS.md and AI-HANDOFF.md supersede earlier recommendations. Exact next action in handoff.
