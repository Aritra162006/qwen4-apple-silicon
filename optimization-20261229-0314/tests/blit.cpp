#include "ggml-alloc.h"
#include "qpool.h"
#include "ggml-metal.h"
#include <vector>
#include <cassert>
#include <chrono>
#include <cstring>
#include <cstdio>
using namespace std;

int main() {
    auto b = ggml_backend_metal_init(); assert(b);
    auto dev = ggml_backend_get_device(b);
    auto send = (qproc)ggml_backend_reg_get_proc_address(ggml_backend_dev_backend_reg(dev), "qtransfer");
    assert(send);
    const size_t stride = 2 << 20, N = 32, len = N * stride;
    auto ctx = ggml_init({1024 * 1024, nullptr, true});
    auto t = ggml_new_tensor_1d(ctx, GGML_TYPE_I8, len);
    auto buf = ggml_backend_alloc_ctx_tensors(ctx, b); assert(buf);
    qcopy edge{t,len-1,0,1,0};
    assert(send(b,Q_CAN_DIRECT,nullptr,&edge,1));
    edge.n=2;
    assert(!send(b,Q_CAN_DIRECT,nullptr,&edge,1));
    edge.offset=SIZE_MAX;
    assert(!send(b,Q_CAN_DIRECT,nullptr,&edge,1));
    edge.dst=nullptr;
    assert(!send(b,Q_CAN_DIRECT,nullptr,&edge,1));
    printf("DIRECT_BOUNDS_PASS\n");
    qpool p{}; p.stride = stride; p.count = N;
    assert(send(b, Q_INIT, &p, nullptr, 0));
    vector<unsigned char> expected(len), out(len);
    qcopy q[N];
    auto event = ggml_backend_event_new(dev);
    assert(event);

    // 1. Test 1-byte and 2-byte unaligned offsets and sizes (IQ2_XXS=66, IQ2_XS=74, IQ2_S=82)
    {
        ggml_backend_buffer_clear(buf, 0);
        fill(expected.begin(), expected.end(), 0);
        ggml_backend_synchronize(b);
        const size_t test_sizes[] = {66, 74, 82, 1, 3, 5, 270336 + 66, 303104 + 2};
        const size_t test_skews[] = {0, 1, 2, 3, 513, 4094, 4095, 16382};
        const size_t test_dst_offs[] = {0, 2, 66, 140, 222, 4097, 8190, 16383};
        size_t base_dst = 0;
        vector<qcopy> unaligned;
        for (int i = 0; i < 8; i++) {
            size_t skew = test_skews[i];
            size_t n = test_sizes[i];
            size_t dst_off = base_dst + test_dst_offs[i];
            uint8_t * src = p.base + i * stride + skew;
            for (size_t j = 0; j < n; j++) src[j] = (unsigned char)((j * 37 + i * 17 + 7) % 251);
            memcpy(expected.data() + dst_off, src, n);
            unaligned.push_back({t, dst_off, skew, n, (size_t)i});
            base_dst += 512 * 1024;
        }
        bool ok_unaligned = send(b, Q_COPY, &p, unaligned.data(), unaligned.size());
        printf("UNALIGNED_COPY ok=%d\n", (int)ok_unaligned);
        if (ok_unaligned) {
            ggml_backend_synchronize(b);
            ggml_backend_tensor_get(t, out.data(), 0, len);
            assert(out == expected);
            for (int i = 0; i < 8; i++) send(nullptr, Q_WAIT, &p, nullptr, i);
            printf("UNALIGNED_COPY EXACT_MATCH\n");
        }
    }

    // 2. Test multi-copy from the same slot (M4 dedup / M6 coalesce pattern)
    {
        ggml_backend_buffer_clear(buf, 0);
        fill(expected.begin(), expected.end(), 0);
        ggml_backend_synchronize(b);
        uint8_t * src = p.base + 0 * stride;
        for (size_t j = 0; j < 65536; j++) src[j] = (unsigned char)((j * 19 + 5) % 251);
        qcopy mc[3] = {
            {t, 0,          0,     16384, 0},
            {t, 128 * 1024, 16384, 16384, 0},
            {t, 256 * 1024, 0,     16384, 0}, // exact duplicate
        };
        memcpy(expected.data() + 0,          src + 0,     16384);
        memcpy(expected.data() + 128 * 1024, src + 16384, 16384);
        memcpy(expected.data() + 256 * 1024, src + 0,     16384);
        assert(send(b, Q_COPY, &p, mc, 3));
        // Ticket must be busy until completed
        qcopy dup_fail = {t, 0, 0, 64, 0};
        assert(!send(b, Q_COPY, &p, &dup_fail, 1));
        send(nullptr, Q_WAIT, &p, nullptr, 0);
        ggml_backend_synchronize(b);
        ggml_backend_tensor_get(t, out.data(), 0, len);
        assert(out == expected);
        printf("MULTI_COPY_SAME_SLOT EXACT_MATCH\n");
    }

    // 3. Test slot wrap stress (256 pieces across 32 slots with batch=16 — reproduces original B3 race!)
    {
        ggml_backend_buffer_clear(buf, 0);
        fill(expected.begin(), expected.end(), 0);
        ggml_backend_synchronize(b);
        const size_t total_pieces = 256;
        const size_t chunk = 65536;
        vector<qcopy> pending;
        uint64_t in_pending = 0;
        for (size_t i = 0; i < total_pieces; i++) {
            size_t slot = i % N;
            if (in_pending & (1ull << slot)) {
                assert(send(b, Q_COPY, &p, pending.data(), pending.size()));
                pending.clear();
                in_pending = 0;
            }
            send(nullptr, Q_WAIT, &p, nullptr, slot);
            uint8_t * src = p.base + slot * stride;
            for (size_t j = 0; j < chunk; j++) src[j] = (unsigned char)((j * 13 + i * 71 + 3) % 251);
            size_t dst_off = i * chunk;
            memcpy(expected.data() + dst_off, src, chunk);
            pending.push_back({t, dst_off, 0, chunk, slot});
            in_pending |= (1ull << slot);
            if (pending.size() == 16) {
                assert(send(b, Q_COPY, &p, pending.data(), pending.size()));
                pending.clear();
                in_pending = 0;
            }
        }
        if (!pending.empty()) {
            assert(send(b, Q_COPY, &p, pending.data(), pending.size()));
        }
        ggml_backend_synchronize(b);
        ggml_backend_tensor_get(t, out.data(), 0, total_pieces * chunk);
        assert(memcmp(out.data(), expected.data(), total_pieces * chunk) == 0);
        for (size_t s = 0; s < N; s++) send(nullptr, Q_WAIT, &p, nullptr, s);
        printf("SLOT_WRAP_256 EXACT_MATCH\n");
    }

    // 4. Test Q_POLL non-blocking API
    {
        assert(send(nullptr, Q_POLL, &p, nullptr, 0));
        qcopy pc = {t, 0, 0, 1024, 0};
        assert(send(b, Q_COPY, &p, &pc, 1));
        int spins = 0;
        while (!send(nullptr, Q_POLL, &p, nullptr, 0) && spins < 10000000) spins++;
        assert(send(nullptr, Q_POLL, &p, nullptr, 0));
        printf("Q_POLL_OK spins=%d\n", spins);
    }

    // 5. Original throughput benchmark (batch 0,1,2,4,8,16,32)
    for (int trial = 0; trial < 3; trial++) {
        for (size_t batch : {0, 1, 2, 4, 8, 16, 32}) {
            ggml_backend_buffer_clear(buf, 0);
            fill(expected.begin(), expected.end(), 0);
            ggml_backend_synchronize(b);
            size_t bytes = 0, calls = 0;
            double submit = 0;
            for (size_t r = 0; r < 12; r++) {
                for (size_t i = 0; i < N; i++) {
                    send(nullptr, Q_WAIT, &p, nullptr, i);
                    size_t skew = (i * 512) % 16384, n = (r == 0 && i == 0) ? stride : 270336 + (i % 3) * 32768;
                    auto src = p.base + i * stride + skew;
                    for (size_t j = 0; j < n; j++) src[j] = (j * 31 + r * 47 + i * 13 + trial) % 251;
                    q[i] = {t, i * stride + skew, skew, n, i};
                    memcpy(expected.data() + q[i].offset, src, n);
                    bytes += n;
                }
                auto start = chrono::steady_clock::now();
                for (size_t i = 0; i < N; i += batch ? batch : 1) {
                    if (batch) assert(send(b, Q_COPY, &p, q + i, batch));
                    else {
                        ggml_backend_tensor_set_async(b, t, p.base + i * stride + q[i].skew, q[i].offset, q[i].n);
                        ggml_backend_event_record(event, b);
                    }
                    calls++;
                }
                ggml_backend_synchronize(b);
                submit += chrono::duration<double, milli>(chrono::steady_clock::now() - start).count();
                ggml_backend_tensor_get(t, out.data(), 0, len);
                assert(out == expected);
            }
            printf("{\"trial\":%d,\"batch\":%zu,\"bytes\":%zu,\"commands\":%zu,\"ms\":%.5f}\n",
                   trial, batch, bytes, calls * (batch ? 1 : 2), submit);
            fflush(stdout);
        }
    }

    // 6. Bounds & rejection test
    q[0].n = stride + 1;
    send(nullptr, Q_WAIT, &p, nullptr, 0);
    assert(!send(b, Q_COPY, &p, q, 1));
    q[0].n = 4;
    assert(send(b, Q_COPY, &p, q, 1));
    send(nullptr, Q_FREE, &p, nullptr, 0);
    ggml_backend_synchronize(b);
    ggml_backend_event_free(event);
    ggml_backend_buffer_free(buf);
    ggml_free(ctx);
    ggml_backend_free(b);
    printf("ALL_TESTS_PASSED\n");
    return 0;
}
