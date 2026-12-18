#include <sys/types.h>
#include <sys/procfs.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
#define MS(x) ((unsigned long)(x).tv_sec*1000UL+(x).tv_nsec/1000000UL)
int main(int argc,char **argv){
    char name[64];
    prstatus_t st;
    prpsinfo_t info;
    prusage_t usage;
    unsigned interval=getenv("SST251_SAMPLE_1S") ? 1 : 5;
    long kb=sysconf(_SC_PAGESIZE)/1024;
    if(argc!=2 || atoi(argv[1])<=0 || kb<=0) return 2;
    sprintf(name,"/proc/%d",atoi(argv[1]));
    int fd=open(name,O_RDONLY);
    if(fd<0){perror(name);return 1;}
    puts("epoch rssKiB virtKiB brkKiB userMs sysMs minor major");
    for(;;){
        if(ioctl(fd,PIOCPSINFO,&info)<0 || ioctl(fd,PIOCSTATUS,&st)<0 ||
           ioctl(fd,PIOCUSAGE,&usage)<0){perror(name);return 1;}
        printf("%ld %ld %ld %lu %lu %lu %lu %lu\n",(long)time(0),info.pr_rssize*kb,
          info.pr_size*kb,st.pr_brksize/1024UL,MS(usage.pr_utime),MS(usage.pr_stime),
          usage.pr_minf,usage.pr_majf);
        fflush(stdout);
        sleep(interval);
    }
}
