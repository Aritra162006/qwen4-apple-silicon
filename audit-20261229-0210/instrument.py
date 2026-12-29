from pathlib import Path
root=Path(__file__).parent/'llama.cpp-b13759'
h=r'''
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
namespace qa {
inline bool on=getenv("AUDIT_NS")!=nullptr;
inline std::atomic<long long> v[16]{};
inline long long now(){return on?std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count():0;}
struct timer{int i;long long a=now();~timer(){if(on)v[i]+=now()-a;}};
struct dump{long long a=now();~dump(){if(on){
fprintf(stderr,"\nQANS %lld %lld",a,now());for(auto &x:v)fprintf(stderr," %lld",x.exchange(0));fprintf(stderr,"\n");}}};
}
'''
def patch(file,changes):
 p=root/file
 s=p.read_text()
 for needle,edit in changes:
  assert needle in s,needle
  s=s.replace(needle,edit.replace('@',needle),1)
 p.write_text(h+s)
patch('src/llama-moe-cache.cpp',[
('void upload(ggml_backend_t backend, const std::vector<range> & ranges) {','@ qa::timer qt{0};'),
('const ssize_t n = pread','auto before_io=qa::now(); @'),
('p.offs + done));','@ if(qa::on){qa::v[1]+=qa::now()-before_io;qa::v[2]++;if(n>0)qa::v[3]+=n;}'),
('cv_done.wait(lock, [&] { return state[i] != 0; });','{qa::timer q{4};@}'),
('ggml_backend_tensor_set_async(backend, p.dst, data, p.dst_offs, p.n);','{qa::timer q{5};@}'),
('if (!g.lru.plan(pil','auto qa_start=qa::now(); @'),
('if (has_cpu) {\n            int32_t * cpu_map','if(qa::on){qa::v[6]+=qa::now()-qa_start;qa::v[7]+=n_hit;qa::v[8]+=fills.size()+cpu.size();} @')])
patch('src/llama-context.cpp',[('void llama_context::synchronize() {','@ qa::timer q{9};')])
patch('tools/server/server-context.cpp',[('void update_slots() {','@ qa::dump report;'),('common_speculative_draft(spec.get());','{qa::timer q{10};@}'),('pre_decode();\n        } catch','pre_decode();\n        } catch'),*[(f'scoped_timer t(t_{k}, n_{k});','@ qa::timer qt{'+str(i)+'};') for i,k in enumerate(['pre_decode','decode','post_decode'],11)],('ok = common_speculative_process(spec.get(), batch.view);','{qa::timer q{14};@}'),('accepted = common_sampler_sample_and_accept_n(slot.smpl.get(), slot.ctx_tgt, spec_i_batch, slot.spec_draft);','{qa::timer q{15};@}')])
