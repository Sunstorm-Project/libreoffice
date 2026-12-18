#define _STRUCTURED_PROC 1
#include <procfs.h>
#include <sys/time.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
void sample(const char *s){
 char path[64];sprintf(path,"/proc/%ld/psinfo",(long)getpid());FILE *f=fopen(path,"r");
 psinfo_t p;if(!f||fread(&p,sizeof(p),1,f)!=1)exit(9);fclose(f);
 printf("%s RSS_KiB=%lu virtual_KiB=%lu\n",s,(unsigned long)p.pr_rssize,(unsigned long)p.pr_size);
}
