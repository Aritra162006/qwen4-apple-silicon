# ZipMoE portability

[ZipMoE](https://arxiv.org/pdf/2601.21198) evaluates a 64 GB Jetson AGX Orin. Its BF16 sign/mantissa and exponent split has no direct analogue in packed IQ2 indices and scales. Preserve original blocks.

Inspected [codec source](https://github.com/npnothard/ZipMoE-ICML26/blob/1d0a56af1bb08d4c26ff850f557e2db439ef93b5/csrc/tensor_engine/compressors.cpp) with Zstandard contexts and LZ4HC, [planner](https://github.com/npnothard/ZipMoE-ICML26/blob/1d0a56af1bb08d4c26ff850f557e2db439ef93b5/runtime/cache_planning.py) scanning splits using CUDA device memory and delay estimates, and [scheduler](https://github.com/npnothard/ZipMoE-ICML26/blob/1d0a56af1bb08d4c26ff850f557e2db439ef93b5/csrc/prefetch/task_scheduler.cpp) branching on CUDA device placement.

Portable experiment: offline encode independent blocks, keep raw fallback, verify lengths and exact reconstruction. Require saved bytes / effective read bandwidth to exceed exposed decode, lookup and copy time. On Apple budget shared allocations once, subtract KV, system headroom and scratch. Reuse existing double buffering. Only if viable, overlap cold reads with warm reconstruction, retain hot reconstructed slots to avoid repeat decoding and evict by avoided service time per byte. Use Metal completion fences and fixed scratch limits. Preserve accumulation order. No Jetson speedup extrapolated.
