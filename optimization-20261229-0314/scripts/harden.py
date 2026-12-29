from pathlib import Path
s=Path('source/llama.cpp-b13759')
m=s/'ggml/src/ggml-metal'
def change(f,k,v):
 t=f.read_text()
 assert t.count(k)==1
 f.write_text(t.replace(k,v))
change(m/'ggml-metal.cpp','    return qmetal(b ?', '''    if (op == Q_COPY || op == Q_CAN_DIRECT) {
        if (!b || !c || !n) return false;
        for (size_t i=0;i<n;i++) {
            const auto * t=c[i].dst;
            if (!t || !t->data || !c[i].n || c[i].offset>=ggml_nbytes(t) || c[i].n>ggml_nbytes(t)-c[i].offset) return false;
            auto buf=t->view_src ? t->view_src->buffer : t->buffer;
            if (!buf || ggml_backend_buft_get_device(ggml_backend_buffer_get_type(buf))!=ggml_backend_get_device(b)) return false;
        }
    }
    return qmetal(b ?''')
change(m/'ggml-metal-context.m','            uint8_t * expected_ptr =','            if (bid.offs > mb.length) return false;\n            uint8_t * expected_ptr =')
r=s/'src/llama-moe-cache.cpp'
k='            if (all_direct && st.send(backend, Q_CAN_DIRECT, nullptr, checks.data(), checks.size())) {'
change(r,k,'''            // Concurrent preads must not race on aliased views or host mirrors.
            // A conflicting batch uses the original ordered transfers instead.
            if (all_direct && st.send(backend, Q_CAN_DIRECT, nullptr, checks.data(), checks.size())) {
                std::vector<std::pair<uintptr_t, size_t>> writes;
                writes.reserve(2*ranges.size());
                for (const auto & r : ranges) {
                    writes.emplace_back((uintptr_t)r.dst->data + r.offs, r.size);
                    if (r.host_dst) writes.emplace_back((uintptr_t)r.host_dst, r.size);
                }
                std::sort(writes.begin(), writes.end());
                for (size_t i=1; i<writes.size(); ++i) {
                    if (writes[i].first-writes[i-1].first < writes[i-1].second) {
                        ggml_backend_synchronize(backend);
                        for (const auto & r : ranges) {
                            if (r.host_dst) memcpy(r.host_dst,r.src,r.size);
                            ggml_backend_tensor_set( r.dst,r.src,r.offs,r.size);
                        }
                        LLAMA_LOG_WARN("QDIRECT overlapping ranges, ordered fallback\\n");
                        return;
                    }
                }''')
change(r,'                                total_direct_bytes += nxt.size;','                                // Fan-out adds useful bytes but no additional direct read.')
