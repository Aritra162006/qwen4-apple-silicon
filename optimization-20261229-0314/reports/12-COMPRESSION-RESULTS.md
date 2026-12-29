# MEASURED sample, REJECTED for integration

experiments/probe.py reads 60 original GGUF projection blocks (20,037,632 bytes total), layers 0 through 40 every five plus 39, gate/up/down, frequency extremes on the training prefix (MTP layer 40 unobserved). Each of 180 encodings passed four byte comparisons. See experiments/compression.jsonl. IQ2 XXS/XS/S use 66/74/82 bytes per 256 weights, half scale then 64 packed bytes, XS adds eight scales and S adds eight high-bit bytes and eight scales. MTP Q4_K uses 144. Mean entropy 7.93 bits/byte, high scale byte 2.12. Estimated storage includes 4 KiB alignment and 24 index bytes per projection.

|Codec|Stored/raw|Encode ms|Decode ms|
|---|---:|---:|---:|
|LZ4|1.01234|2.53|0.94|
|Zstd 1|1.00743|27.56|4.51|
|Byte transpose + Zstd 1|0.99803|45.93|40.12|

Single-thread totals, median of four decodes per block, Python transpose included. Process peak 59.4 MB. Even the best size saves only 0.011 ms at audit 3567.53 MiB/s, about 0.2% extra capacity. Fully overlapped time still exceeds raw 5.36 ms because reconstruction alone costs 40 ms. Serial adds both costs. Metal staging volume unchanged. No persistent artifacts, corruption tests, logits, contention, random-access or model qualification. No multi-state tier justified.
