#include <sys/types.h>
#include <sys/procfs.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <thread.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <dlfcn.h>
static prmap_t maps[4096];
static char vec[65536];
static void* sample(void *arg){
 (void)arg;
 sleep(48);
 char path[64];sprintf(path,"/proc/%d",(int)getpid());
 int fd=open(path,O_RDONLY),count=0;
 prstatus_t st;prpsinfo_t info;
 unsigned long page=sysconf(_SC_PAGESIZE);
 if(fd<0||ioctl(fd,PIOCPSINFO,&info)<0||ioctl(fd,PIOCSTATUS,&st)<0||
    ioctl(fd,PIOCNMAP,&count)<0||count<1||count>=4000||ioctl(fd,PIOCMAP,maps)<0){
    perror("map error");return NULL;
 }
 close(fd);
 fprintf(stderr,"rss %ld mappings %d\n",info.pr_rssize*(page/1024),count);
 int errors=0;
 for(int i=0;i<4096&&maps[i].pr_size;i++){
    prmap_t *m=&maps[i]; unsigned long resident=0;
    unsigned long a=(unsigned long)m->pr_vaddr,b=(unsigned long)st.pr_brkbase;
    unsigned long pages=(m->pr_size+page-1)/page;
    if(pages>sizeof vec||mincore(m->pr_vaddr,m->pr_size,vec)<0){errors++;continue;}
    for(unsigned long j=0;j<pages;j++)if(vec[j]&1)resident++;
    if(!resident)continue;
    Dl_info di={0};const char* name="unnamed";
    if(a<b+st.pr_brksize && a+m->pr_size>b)name="heap";
    else if(m->pr_mflags&MA_STACK)name="stack";
    else if(dladdr(m->pr_vaddr,&di)&&di.dli_fname){
       const char *slash=strrchr(di.dli_fname,'/');
       name=slash?slash+1:di.dli_fname;
    }
    if (!strcmp(name,"libsofficeapp.so")) {
        static char bits[16385];
        const char *hex="0123456789abcdef";
        for(unsigned long j=0;j<pages;j+=4){
            unsigned nibble=0;
            for(unsigned k=0;k<4 && j+k<pages;k++)nibble|=(vec[j+k]&1)<<k;
            bits[j/4]=hex[nibble];
        }
        bits[(pages+3)/4]=0;
        fprintf(stderr,"corebits %lx %lu %lu %s\n",a-(unsigned long)di.dli_fbase,page,pages,bits);
    }
    fprintf(stderr,"%s %lx %lu\n",name,m->pr_mflags,resident*(page/1024));
 }
 fprintf(stderr,"mapcode=%d\n",errors);
 return NULL;
}
void start_sample(void){
 if(thr_create(NULL,0,sample,NULL,THR_DETACHED,NULL))fputs("sampler failed\n",stderr);
}
