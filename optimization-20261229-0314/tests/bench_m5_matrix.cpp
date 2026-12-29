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
#include <algorithm>
#include <cassert>

struct Job { int fd; size_t off; size_t len; size_t dst_off; };

static double median(std::vector<double> v) {
    std::sort(v.begin(), v.end());
    size_t n = v.size();
    return n % 2 ? v[n/2] : 0.5 * (v[n/2 - 1] + v[n/2]);
}

int main() {
    const char * p1 = "../models/Qwen4-35B-A3B-Ora-2.6bpw-00001-of-00002.gguf";
    int fd = open(p1, O_RDONLY);
    assert(fd >= 0);
    assert(fcntl(fd, F_NOCACHE, 1) == 0);

    // Exact 32K audit per-token volume: ~500 expert-projection pieces, ~152.8 MiB
    const size_t n_jobs = 528;
    const size_t expert_b = 303104; // IQ2_XS (152.6 MiB total)
    const size_t dst_bytes = 256 * 1024 * 1024;
    auto b = ggml_backend_metal_init(); assert(b);
    auto dev = ggml_backend_get_device(b);
    auto send = (qproc)ggml_backend_reg_get_proc_address(ggml_backend_dev_backend_reg(dev), "qtransfer");
    assert(send);
    auto ctx = ggml_init({1024 * 1024, nullptr, true});
    auto bank = ggml_new_tensor_1d(ctx, GGML_TYPE_I8, dst_bytes);
    auto smap = ggml_new_tensor_1d(ctx, GGML_TYPE_I32, 1024); // 4 KiB slot_map
    auto bank_buf = ggml_backend_alloc_ctx_tensors(ctx, b); assert(bank_buf);
    uint8_t * bank_base = (uint8_t *)bank->data;
    uint8_t * smap_base = (uint8_t *)smap->data;
    std::vector<uint8_t> smap_host(4096, 42);

    // Check Q_CAN_DIRECT
    qcopy chk_bank{bank, 0, 0, expert_b, 0};
    qcopy chk_map{smap, 0, 0, 4096, 0};
    assert(send(b, Q_CAN_DIRECT, nullptr, &chk_bank, 1));
    assert(send(b, Q_CAN_DIRECT, nullptr, &chk_map, 1));
    printf("Q_CAN_DIRECT verified for bank and slot_map\n");

    qpool pool{}; pool.stride = 2 << 20; pool.count = 32;
    assert(send(b, Q_INIT, &pool, nullptr, 0));

    auto make_jobs = [&](int trial) {
        std::vector<Job> jobs(n_jobs);
        for (size_t i = 0; i < n_jobs; i++) {
            size_t layer_off = 654934016ULL + ((i + trial * 7) % 35) * 260000000ULL;
            size_t exp_id = (i * 97 + trial * 53 + (i / 35) * 31) % 256;
            size_t off = layer_off + exp_id * expert_b;
            if (off + expert_b > 11000000000ULL) off = 654934016ULL + (exp_id * expert_b);
            jobs[i] = {fd, off, expert_b, ((i * expert_b) % (dst_bytes - expert_b))};
        }
        return jobs;
    };

    const double mib = (n_jobs * expert_b) / 1048576.0;
    const int TRIALS = 5;

    auto bench_direct = [&](const char * label, int n_thr, bool slotmap_direct, bool slotmap_async) {
        std::vector<double> ts;
        for (int tr = 0; tr < TRIALS; tr++) {
            auto jobs = make_jobs(tr);
            auto t0 = std::chrono::steady_clock::now();
            std::atomic<size_t> idx{0};
            std::vector<std::thread> vec;
            for (int t = 0; t < n_thr; t++) {
                vec.emplace_back([&]() {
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
            for (auto & t : vec) t.join();
            if (slotmap_direct) {
                for (int l = 0; l < 40; l++) memcpy(smap_base, smap_host.data(), 4096);
            } else if (slotmap_async) {
                for (int l = 0; l < 40; l++) ggml_backend_tensor_set_async(b, smap, smap_host.data(), 0, 4096);
                ggml_backend_synchronize(b);
            }
            ts.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
        }
        double med = median(ts);
        printf("{\"label\":\"%s\",\"thr\":%d,\"mib\":%.2f,\"median_ms\":%.3f,\"min_ms\":%.3f,\"max_ms\":%.3f,\"eff_bw_mib_s\":%.1f}\n",
               label, n_thr, mib, med, *std::min_element(ts.begin(), ts.end()),
               *std::max_element(ts.begin(), ts.end()), mib / (med / 1000.0));
        fflush(stdout);
    };

    auto bench_staged = [&](const char * label, int n_thr, size_t batch, bool include_slotmap_async) {
        std::vector<double> ts;
        auto event = ggml_backend_event_new(dev);
        for (int tr = 0; tr < TRIALS; tr++) {
            auto jobs = make_jobs(tr);
            auto t0 = std::chrono::steady_clock::now();
            size_t pos = 0;
            while (pos < n_jobs) {
                size_t chunk = std::min<size_t>(32, n_jobs - pos);
                std::atomic<size_t> idx{0};
                std::vector<std::thread> vec;
                for (int t = 0; t < n_thr; t++) {
                    vec.emplace_back([&]() {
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
                for (auto & t : vec) t.join();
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
            if (include_slotmap_async) {
                for (int l = 0; l < 40; l++) ggml_backend_tensor_set_async(b, smap, smap_host.data(), 0, 4096);
                ggml_backend_synchronize(b);
            }
            ts.push_back(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
        }
        ggml_backend_event_free(event);
        double med = median(ts);
        printf("{\"label\":\"%s\",\"thr\":%d,\"mib\":%.2f,\"median_ms\":%.3f,\"min_ms\":%.3f,\"max_ms\":%.3f,\"eff_bw_mib_s\":%.1f}\n",
               label, n_thr, mib, med, *std::min_element(ts.begin(), ts.end()),
               *std::max_element(ts.begin(), ts.end()), mib / (med / 1000.0));
        fflush(stdout);
    };

    bench_staged("B1_upstream_set_async+ev+smap", 8, 0, true);
    bench_staged("B1_upstream_set_async+ev",      8, 0, false);
    bench_staged("B3_pool_batch1",                8, 1, false);
    bench_staged("B3_pool_batch4",                8, 4, false);
    bench_staged("B3_pool_batch16",               8, 16, false);
    bench_staged("B3_pool_batch32",               8, 32, false);
    bench_direct("B4_direct_to_bank",             4, false, false);
    bench_direct("B4_direct_to_bank",             6, false, false);
    bench_direct("B4_direct_to_bank",             8, false, false);
    bench_direct("B4_direct_to_bank",             10, false, false);
    bench_direct("B4_direct_to_bank",             12, false, false);
    bench_direct("B4_direct_to_bank",             16, false, false);
    bench_direct("B5_direct+40x_smap_memcpy",     8, true, false);
    bench_direct("B5_direct+40x_smap_async",      8, false, true);

    send(nullptr, Q_FREE, &pool, nullptr, 0);
    ggml_backend_buffer_free(bank_buf);
    ggml_free(ctx);
    ggml_backend_free(b);
    close(fd);
    return 0;
}
