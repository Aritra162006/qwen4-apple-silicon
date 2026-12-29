#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <vector>
#include <chrono>
#include <cassert>

int main() {
    const char * path = "../models/Qwen4-35B-A3B-Ora-2.6bpw-00001-of-00002.gguf";
    int fd_buf = open(path, O_RDONLY);
    int fd_nc  = open(path, O_RDONLY);
    assert(fd_buf >= 0 && fd_nc >= 0);
    int rc = fcntl(fd_nc, F_NOCACHE, 1);
    printf("F_NOCACHE rc=%d\n", rc);

    // Reference bytes read via buffered fd at unaligned offsets (like blk.1 mod4k=768)
    const size_t test_offs[] = {654934016, 899093248, 899093248 + 303104, 5836089600ULL};
    const size_t test_lens[] = {303104, 303104, 303104, 335872};
    uint8_t * aligned_buf = nullptr;
    assert(posix_memalign((void **)&aligned_buf, 16384, 2 * 1024 * 1024) == 0);
    uint8_t * unaligned_buf = aligned_buf + 768;

    for (int i = 0; i < 4; i++) {
        std::vector<uint8_t> ref(test_lens[i]);
        ssize_t r0 = pread(fd_buf, ref.data(), test_lens[i], (off_t)test_offs[i]);
        assert(r0 == (ssize_t)test_lens[i]);
        ssize_t r1 = pread(fd_nc, unaligned_buf, test_lens[i], (off_t)test_offs[i]);
        bool match = (r1 == (ssize_t)test_lens[i]) && (memcmp(ref.data(), unaligned_buf, test_lens[i]) == 0);
        printf("UNALIGNED F_NOCACHE i=%d off=%zu len=%zu ret=%zd match=%d\n",
               i, test_offs[i], test_lens[i], r1, (int)match);
    }

    // Measure 8-thread random expert reads: aligned+skew vs direct unaligned vs memcpy overhead
    const size_t stride = 303104;
    const size_t n_reads = 400; // ~115 MiB
    std::vector<off_t> offs(n_reads);
    for (size_t i = 0; i < n_reads; i++) {
        offs[i] = (off_t)(899093248 + ((i * 73) % 256) * stride);
    }

    auto bench_mode = [&](const char * label, bool align_read, bool do_memcpy) {
        std::vector<uint8_t> dst(stride);
        auto t0 = std::chrono::steady_clock::now();
        size_t total_ret = 0, total_useful = 0;
        for (size_t i = 0; i < n_reads; i++) {
            size_t off = (size_t)offs[i];
            if (align_read) {
                size_t skew = off & 16383;
                size_t start = off - skew;
                size_t len = (skew + stride + 16383) & ~16383ULL;
                ssize_t r = pread(fd_nc, aligned_buf, len, (off_t)start);
                if (r > 0) total_ret += r;
                if (do_memcpy) memcpy(dst.data(), aligned_buf + skew, stride);
            } else {
                ssize_t r = pread(fd_nc, unaligned_buf, stride, (off_t)off);
                if (r > 0) total_ret += r;
                if (do_memcpy) memcpy(dst.data(), unaligned_buf, stride);
            }
            total_useful += stride;
        }
        double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
        printf("MODE %-24s ms=%7.2f useful=%.1fMiB ret=%.1fMiB bw=%.0fMiB/s\n",
               label, ms, total_useful / 1048576.0, total_ret / 1048576.0,
               (total_useful / 1048576.0) / (ms / 1000.0));
    };

    bench_mode("aligned16k_no_copy", true, false);
    bench_mode("aligned16k_with_memcpy", true, true);
    bench_mode("direct_unaligned_no_copy", false, false);
    bench_mode("direct_unaligned_memcpy", false, true);

    free(aligned_buf);
    close(fd_buf);
    close(fd_nc);
    return 0;
}
