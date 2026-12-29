# Prefill Optimization

Raw QANS aggregation excludes the startup-only row and stops at the first decode cycle. 4/8/16/32K yielded 149.76/285.77/557.14/1088.85 GiB. 32K had 2,000,323 calls, 469.05 s upload, 221.26 s async host, 24.27 s ready wait and 223.52 s residual. 131 records average 8.31 GiB returned. This does not measure unique expert coverage. The large path fills unused host slots and slots duplicated on device. Consecutive fills can already merge. Increasing batch may increase peak memory and union size. The 512/512 large benchmark switch is unqualified. No measured prefill gain.
