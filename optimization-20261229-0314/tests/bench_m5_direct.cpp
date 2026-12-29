#include "ggml-alloc.h"
#include "ggml-metal.h"
#include "qpool.h"
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <thread>
#include <atomic>
#include <chrono>
#include <cassert>

struct Job { int fd; size_t off; size_t len; size_t dst_off; };

int main() {
    const char * p1 = "../models/Qwen4-35B-A3B-Ora-2.6bpw-00001-of-00002.gguf";
    int fd = open(p1, O_RDONLY);
    assert(fd >= 0);
    assert(fcntl(fd, F_NOCACHE, 1) == 0);

    // 40 layers worth of simulated single-token misses (~150 MiB, ~500 expert projections across shard 1)
    const size_t n_jobs = 500;
    const size_t expert_b = 303104; // IQ2_XS (mod 4096 = 0, mod 16384 = 8192)
    const size_t dst_bytes = 256 * 1024 * 1024;
    auto b = ggml_backend_metal_init(); assert(b);
    auto dev = ggml_backend_get_device(b);
    auto send = (qproc)ggml_backend_reg_get_proc_address(ggml_backend_dev_backend_reg(dev), "qtransfer");
    assert(send);
    auto ctx = ggml_init({1024 * 1024, nullptr, true});
    auto bank = ggml_new_tensor_1d(ctx, GGML_TYPE_I8, dst_bytes);
    auto bank_buf = ggml_backend_alloc_ctx_tensors(ctx, b); assert(bank_buf);
    uint8_t * bank_base = (uint8_t *)ggml_backend_buffer_get_base(bank_buf);
    printf("bank_base=%p is_host=%d mod16k=%zu\n", bank_base, (int)ggml_backend_buffer_is_host(bank_buf),
           (size_t)((uintptr_t)bank_base & 16383));
    assert(bank_base != nullptr);

    // Build deterministic spread-out offsets across the 11 GB shard (real cold SSD I/O with F_NOCACHE!)
    std::vector<Job> jobs(n_jobs);
    for (size_t i = 0; i < n_jobs; i++) {
        size_t layer_off = 654934016ULL + (i % 35) * 260000000ULL;
        size_t exp_id = (i * 97 + (i / 35) * 31) % 256;
        size_t off = layer_off + exp_id * expert_b;
        if (off + expert_b > 11000000000ULL) off = 654934016ULL + (exp_id * expert_b);
        jobs[i] = {fd, off, expert_b, (i * expert_b) % (dst_bytes - expert_b)};
    }

    qpool pool{}; pool.stride = 2 << 20; pool.count = 32;
    assert(send(b, Q_INIT, &pool, nullptr, 0));

    auto run_direct = [&](const char * label, int n_thr) {
        auto t0 = std::chrono::steady_clock::now();
        std::atomic<size_t> idx{0};
        std::vector<std::thread> ts;
        for (int t = 0; t < n_thr; t++) {
            ts.emplace_back([&]() {
                for (;;) {
                    size_t i = idx.fetch_add(1, std::memory_order_relaxed);
                    if (i >= n_jobs) break;
                    const Job & j = jobs[i];
                    size_t done = 0;
                    while (done < j.len) {
                        ssize_t r = pread(j.fd, bank_base + j.dst_off + done, j.len - done, (off_t)(j.off + done));
                        assert(r > 0);
                        done += (size_t)r;
                    }
                }
            });
        }
        for (auto & t : ts) t.join();
        double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
        double mib = (n_jobs * expert_b) / 1048576.0;
        printf("%-28s thr=%2d ms=%7.2f mib=%.1f eff_bw=%6.0f MiB/s\n", label, n_thr, ms, mib, mib / (ms / 1000.0));
    };

    auto run_direct_split = [&](const char * label, int n_thr) {
        // Read unaligned head/tail into per-thread 16K bounce buf, aligned middle straight into bank_base!
        auto t0 = std::chrono::steady_clock::now();
        std::atomic<size_t> idx{0};
        std::vector<std::thread> ts;
        for (int t = 0; t < n_thr; t++) {
            ts.emplace_back([&]() {
                uint8_t * bounce = nullptr;
                assert(posix_memalign((void **)&bounce, 16384, 32768) == 0);
                for (;;) {
                    size_t i = idx.fetch_add(1, std::memory_order_relaxed);
                    if (i >= n_jobs) break;
                    const Job & j = jobs[i];
                    uint8_t * dst = bank_base + j.dst_off;
                    // If file off and dst have same alignment mod 16384, we can do aligned bulk read!
                    size_t f_mod = j.off & 16383;
                    size_t d_mod = (uintptr_t)dst & 16383;
                    if (f_mod == d_mod && j.len >= 32768) {
                        size_t head = f_mod ? (16384 - f_mod) : 0;
                        if (head) {
                            ssize_t r = pread(j.fd, bounce, 16384, (off_t)(j.off - f_mod));
                            assert(r == 16384);
                            memcpy(dst, bounce + f_mod, head);
                        }
                        size_t mid = (j.len - head) & ~16383ULL;
                        if (mid) {
                            ssize_t r = pread(j.fd, dst + head, mid, (off_t)(j.off + head));
                            assert(r == (ssize_t)mid);
                        }
                        size_t tail = j.len - head - mid;
                        if (tail) {
                            ssize_t r = pread(j.fd, bounce, 16384, (off_t)(j.off + head + mid));
                            assert(r >= (ssize_t)tail);
                            memcpy(dst + head + mid, bounce, tail);
                        }
                    } else {
                        size_t done = 0;
                        while (done < j.len) {
                            ssize_t r = pread(j.fd, dst + done, j.len - done, (off_t)(j.off + done));
                            assert(r > 0);
                            done += (size_t)r;
                        }
                    }
                }
                free(bounce);
            });
        }
        for (auto & t : ts) t.join();
        double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
        double mib = (n_jobs * expert_b) / 1048576.0;
        printf("%-28s thr=%2d ms=%7.2f mib=%.1f eff_bw=%6.0f MiB/s\n", label, n_thr, ms, mib, mib / (ms / 1000.0));
    };

    auto run_staged_blit = [&](const char * label, int n_thr, size_t batch) {
        auto t0 = std::chrono::steady_clock::now();
        size_t pos = 0;
        auto event = ggml_backend_event_new(dev);
        while (pos < n_jobs) {
            size_t chunk = std::min<size_t>(32, n_jobs - pos);
            std::atomic<size_t> idx{0};
            std::vector<std::thread> ts;
            for (int t = 0; t < n_thr; t++) {
                ts.emplace_back([&]() {
                    for (;;) {
                        size_t k = idx.fetch_add(1, std::memory_order_relaxed);
                        if (k >= chunk) break;
                        const Job & j = jobs[pos + k];
                        size_t skew = j.off & 16383;
                        size_t start = j.off - skew;
                        size_t n_read = (skew + j.len + 16383) & ~16383ULL;
                        ssize_t r = pread(j.fd, pool.base + k * pool.stride, n_read, (off_t)start);
                        assert(r >= (ssize_t)(skew + j.len));
                    }
                });
            }
            for (auto & t : ts) t.join();
            if (batch == 0) {
                for (size_t k = 0; k < chunk; k++) {
                    const Job & j = jobs[pos + k];
                    size_t skew = j.off & 16383;
                    ggml_backend_tensor_set_async(b, bank, pool.base + k * pool.stride + skew, j.dst_off, j.len);
                    ggml_backend_event_record(event, b);
                }
                ggml_backend_synchronize(b);
            } else {
                for (size_t k = 0; k < chunk; k += batch) {
                    size_t m = std::min(batch, chunk - k);
                    std::vector<qcopy> qc(m);
                    for (size_t x = 0; x < m; x++) {
                        const Job & j = jobs[pos + k + x];
                        qc[x] = {bank, j.dst_off, j.off & 16383, j.len, k + x};
                    }
                    assert(send(b, Q_COPY, &pool, qc.data(), m));
                }
                ggml_backend_synchronize(b);
                for (size_t k = 0; k < chunk; k++) send(nullptr, Q_WAIT, &pool, nullptr, k);
            }
            pos += chunk;
        }
        ggml_backend_event_free(event);
        double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
        double mib = (n_jobs * expert_b) / 1048576.0;
        printf("%-28s thr=%2d ms=%7.2f mib=%.1f eff_bw=%6.0f MiB/s\n", label, n_thr, ms, mib, mib / (ms / 1000.0));
    };

    // Warm up OS metadata once, then compare
    run_staged_blit("B1_staged_set_async+ev", 8, 0);
    run_staged_blit("B3_pool_batch16",        8, 16);
    run_staged_blit("B3_pool_batch32",        8, 32);
    run_direct("M5_direct_to_bank",           8);
    run_direct("M5_direct_to_bank",           12);
    run_direct("M5_direct_to_bank",           16);
    run_direct_split("M5_direct_split16k",    8);

    // Byte-for-byte correctness check on first 16 jobs against buffered pread!
    int fd_buf = open(p1, O_RDONLY);
    std::vector<uint8_t> ref(expert_b);
    for (size_t i = 0; i < 16; i++) {
        const Job & j = jobs[i];
        assert(pread(fd_buf, ref.data(), j.len, (off_t)j.off) == (ssize_t)j.len);
        assert(memcmp(ref.data(), bank_base + j.dst_off, j.len) == 0);
    }
    printf("M5_BANK_DIRECT_EXACT_MATCH (16/16 checked)\n");
    close(fd_buf);

    send(nullptr, Q_FREE, &pool, nullptr, 0);
    ggml_backend_buffer_free(bank_buf);
    ggml_free(ctx);
    ggml_backend_free(b);
    close(fd);
    return 0;
}
