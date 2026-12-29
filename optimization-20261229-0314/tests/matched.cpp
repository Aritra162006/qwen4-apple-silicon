#include "ggml-alloc.h"
#include "ggml-metal.h"
#include "qpool.h"
#include <dispatch/dispatch.h>
#include <fcntl.h>
#include <unistd.h>
#include <cassert>
#include <chrono>
#include <fstream>
#include <map>
#include <string>
#include <vector>
#include <cstring>
using namespace std;
struct Row {int fd; size_t n,off;};
int main(){
 ifstream in("results/layout.tsv");
 vector<Row> rows;map<string,int> files;
 string file,name;size_t layer,n,off;
 while(in>>file>>layer>>name>>n>>off){
  if(!files.count(file)){
   int f=open(("../models/"+file).c_str(),O_RDONLY);
   assert(f>=0 && !fcntl(f,F_NOCACHE,1));files[file]=f;
  }
  rows.push_back({files[file],n,off});
 }
 assert(rows.size()==120 && files.size()==1);
 auto b=ggml_backend_metal_init();assert(b);
 auto dev=ggml_backend_get_device(b);
 auto send=(qproc)ggml_backend_reg_get_proc_address(ggml_backend_dev_backend_reg(dev),"qtransfer");
 const size_t S=512*1024,N=32;
 auto ctx=ggml_init({1024*1024,nullptr,true});
 auto bank=ggml_new_tensor_1d(ctx,GGML_TYPE_I8,N*S);
 auto buf=ggml_backend_alloc_ctx_tensors(ctx,b);assert(buf);
 auto ev=ggml_backend_event_new(dev);assert(ev);
 qpool pool{};pool.stride=S;pool.count=N;
 assert(send && send(b,Q_INIT,&pool,nullptr,0));
 vector<unsigned char> ref(S),out(S);
 auto queue=dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0);
 int modes[]={0,1,16,-1};
 for(int trial=0;trial<4;trial++)for(int step=0;step<4;step++){
  int mode=modes[(step+trial)%4];
  size_t bytes=0,aligned=0,cmd=0; double ms=0;
  for(int chunk=0;chunk<16;chunk++){
   Row tasks[N]; qcopy copies[N]; auto jobs=tasks; auto c=copies;
   for(size_t i=0;i<N;i++){
    size_t k=chunk*N+i;
    auto r=rows[(k*37+trial*7)%rows.size()];
    r.off+=r.n*((k*97+trial*23)%256);jobs[i]=r;
    c[i]={bank,i*S,r.off%16384,r.n,i};
    bytes+=r.n;aligned+=mode<0?r.n:((r.n+c[i].skew+16383)/16384)*16384;
   }
   assert(send(b,Q_CAN_DIRECT,nullptr,c,N));
   auto t=chrono::steady_clock::now();
   auto base=mode<0?(uint8_t*)bank->data:pool.base;
   dispatch_apply(8,queue,^(size_t worker){
    for(size_t i=worker;i<N;i+=8){
     Row r=jobs[i];size_t pad=mode<0?0:c[i].skew;
     size_t len=mode<0?r.n:((r.n+pad+16383)/16384)*16384;
     assert(pread(r.fd,base+i*S,len,r.off-pad)==(ssize_t)len);
    }
   });
   if(mode==0)for(size_t i=0;i<N;i++){
    ggml_backend_tensor_set_async(b,bank,base+i*S+c[i].skew,i*S,c[i].n);
    ggml_backend_event_record(ev,b);cmd+=2;
   }
   if(mode>0)for(int i=0;i<32;i+=mode){assert(send(b,Q_COPY,&pool,c+i,mode));cmd++;}
   ggml_backend_synchronize(b);
   if(mode>0)for(size_t i=0;i<N;i++)send(nullptr,Q_WAIT,&pool,nullptr,i);
   ms+=chrono::duration<double,milli>(chrono::steady_clock::now()-t).count();
   for(size_t i=0;i<N;i++){
    Row r=jobs[i];assert(pread(r.fd,ref.data(),r.n,r.off)==(ssize_t)r.n);
    ggml_backend_tensor_get(bank,out.data(),i*S,r.n);
    assert(!memcmp(ref.data(),out.data(),r.n));
   }
  }
  printf("{\"trial\":%d,\"mode\":%d,\"bytes\":%zu,\"returned\":%zu,\"commands\":%zu,\"ms\":%.4f,\"exact\":512}\n",trial,mode,bytes,aligned,cmd,ms);fflush(stdout);
 }
 send(nullptr,Q_FREE,&pool,nullptr,0);ggml_backend_event_free(ev);
 ggml_backend_buffer_free(buf);ggml_free(ctx);ggml_backend_free(b);
 for(auto & x:files)close(x.second);
}
