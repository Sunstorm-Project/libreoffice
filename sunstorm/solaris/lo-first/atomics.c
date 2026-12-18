#include <stdio.h>
#include <sys/time.h>
int main(void){
 int v=0;
 if (__sync_add_and_fetch(&v,1)!=1 || __sync_sub_and_fetch(&v,1)!=0) return 1;
 __sync_synchronize();
 if (__sync_val_compare_and_swap(&v,0,1)!=0 || v!=1) return 2;
 hrtime_t start=gethrtime();
 for(int i=0;i<100000;i++){__sync_add_and_fetch(&v,1);__sync_sub_and_fetch(&v,1);}
 printf("v=%d elapsed_us=%ld for 100000 pairs\n",v,(long)((gethrtime()-start)/1000));
 return v!=1;
}
