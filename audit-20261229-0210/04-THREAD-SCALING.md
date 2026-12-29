# Thread sweep

Installed b13759, 8K allocation, 183 populated, 512 MiB, MTP4 at 0.65, batch threads fixed at four. Single process-cold run each in ascending order (matrix.md, configs.jsonl).

|Threads|Decode t/s|TTFT s|CPU ms/t|
|---:|---:|---:|---:|
|4|9.43|5.26|91.0|
|6|9.38|5.79|87.8|
|8|9.94|5.69|81.8|
|10|9.42|5.69|96.1|

No monotonic improvement. Eight led by ~5%, insufficient replication for selection. logs/profile-local/gate.c times an isolated CPU dot product. Its scaling does not predict hybrid decode. Keep inference scheduling configurable and the unrelated animation restriction intact.
