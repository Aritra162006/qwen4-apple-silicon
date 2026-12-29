# Batched Transfer Results

Four rotated trials per mode, 16 groups of 32. Batch 16 took 84.41 ms and 32 submission calls versus 1024 generic blit plus signal calls per 512 pieces. Direct took 54.03 ms with zero per-piece submissions. Counts from executed code paths, excluding verification. Median differences 43.70 and 74.08 ms. Direct also avoids alignment padding (mean 158.00 to 149.99 MiB returned). No end-to-end savings established. Earlier results/m5_matrix used synthetic offsets and different thread scheduling, superseded here.
