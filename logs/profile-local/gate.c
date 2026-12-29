#include <dispatch/dispatch.h>
#include <stdlib.h>
#include <stdio.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <math.h>
#include <stdint.h>
extern void ggml_vec_dot_iq2_xxs_q8_K(int,float*,size_t,const void*,size_t,const void*,size_t,int);
extern size_t ggml_row_size(int,int64_t);
double now(void){return clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW)/1e6;}
int main(int argc,char**argv){
 int fd=open(argv[1],O_RDONLY);size_t row=ggml_row_size(16,2048),sz=row*512*256;
 if(row!=528)return 2;
 char *x=malloc(sz),*y=calloc(1,ggml_row_size(15,2048));float *z=calloc(4096,4);
 if(pread(fd,x,sz,11006752+733085696)!=sz)return 3;
 for(int i=0;i<8;i++){char *p=y+i*292; *(float*)p=0.005;
 for(int j=0;j<256;j++){int v=(j*53%201)-100;p[j+4]=v;((short*)(p+260))[j/16]+=v;}}
 int w[]={4,6,8,10,10,8,6,4};
 for(int r=-1;r<32;r++){int n=r<0?4:w[r%8];double t=now();
 for(int j=0;j<192;j++){
 dispatch_apply(n,dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^(size_t k){
 for(int a=4096*k/n;a<4096*(k+1)/n;a++)ggml_vec_dot_iq2_xxs_q8_K(2048,z+a,0,x+row*((j%32)*4096+a),0,y,0,1);
 });}
 double sum=0;for(int a=0;a<4096;a++)sum+=fabs(z[a]);printf("%d %.6f %.5f\n",n,(now()-t)/192,sum);fflush(stdout);}
}
