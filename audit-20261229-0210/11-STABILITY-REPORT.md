# Stability

The sweep spanned ~42 minutes across separate processes. It does not qualify one long session. Longest completed request was ~722 s. Data in monitor.jsonl sampled roughly every second. Counters are process physical footprint, disk bytes read and written. ps gives RSS KiB and CPU percent. stats gives pressure and swap MiB. See failures.json for stops.

After 32K, 64K MTP stopped after ~250 s. A no-MTP 64K attempt and 4K-capacity 512 MiB MTP smoke launch then stopped. After global pressure normalized, a reduced 128/64 batch launch still hit level 2. No swap jump required. Stop testing under these conditions. No 15-minute sustained pass. The 30/60/120 minute stages were therefore withheld. post.txt showed no llama server before final reduced retry. Compute buffer mismatch warning at 32K exit (165.16 versus 151.29 MiB) warrants allocation tracing, not proof of a leak.

No endurance conclusions about FD growth, orphaning, throttling, database locking, repeated live compaction, checkpoint corruption or degradation. Retry only when other workload pressure subsides. addons.py exercises repeated JS checks and native tool calls with idle periods, not complete agent recovery.
