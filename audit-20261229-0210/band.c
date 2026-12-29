#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
static void *(*volatile copy_bytes)(void *,const void *,size_t)=memcpy; int main(void){size_t n=64ul<<20;char *a=malloc(n),*b=malloc(n);if(!a||!b)return 1; memset(a,1,n);memset(b,2,n);for(int i=0;i<5;i++){double t=clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW);for(int j=0;j<10;j++){copy_bytes(b,a,n);__asm__ volatile("":::"memory");}printf("%.2f\n",20*n/(clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW)-t));}}
