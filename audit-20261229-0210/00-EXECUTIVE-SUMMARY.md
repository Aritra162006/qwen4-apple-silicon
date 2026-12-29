# Qwen4 local audit · December 29, 2026 IST

**Keep production unchanged.** At 32,875 input tokens, 512 MiB cache, MTP4 and disk KV delivered **8.38 t/s**, 691 s TTFT and 3/3 markers. Both 64K profiles stopped on global pressure. No configuration qualified for long-session coding. Evidence in matrix.md, failures.json and reports 03, 08, 11.

|Question|Answer and report|
|---|---|
|1. Time loss|Historical 57.54 ms cannot be split. New 1 GiB short trace shows 48.04 ms upload inside 79.27 ms/t. 03|
|2. Bottlenecks|Expert loading and staging dominate measured short and 32K host spans. 64K blocked by pressure, decode unknown. 03, 08|
|3. Compute threads|4/6/8/10 → 9.43/9.38/9.94/9.42 t/s at 512 MiB. 04|
|4. Compaction pressure|First failure during prefill, separate summary failure. Global guard fired, triggering allocation unknown. 09|
|5. Extra resume|Three handoffs used three of five traced requests. 09|
|6. One resume|No live guarantee. Offline checkpoint and window tests passed. 10|
|7. Endurance|Unqualified. Two smoke starts aborted. 11|
|8. Real coding|5/6 guided excerpt checks and one native tool probe. Autonomous reliability open. 12|
|9. 35 at 32K|No demonstrated path, 4.18× required. 13|
|10. 25 at 64K|No evidence. Neither trial completed. 08|
|11. Relax|Only permit inference thread experiments independently of animation. No further relaxation needed. 04|
|12. Retain|All privacy, pressure, sandbox, single-server and animation protections. 15|
|13. Biggest changes|Prefix TTFT −93%, larger short cache ~36% more throughput. 14|
|14. Fastest stable|None qualified. Best repeated short candidate 12.78 mean t/s with 8K allocation, four threads, 1 GiB, MTP4, 0.65. 14|
|15. Open|GPU attribution, 64K, stable memory, live recovery and broader correctness. 15|
