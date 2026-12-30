#include <sys/types.h>
#include <sys/procfs.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
#include <errno.h>
#include <string.h>
#define MS(x) ((unsigned long)(x).tv_sec*1000UL+(x).tv_nsec/1000000UL)
/* Sample only a private daemon started by our own launcher. Keep the
   same proc descriptor for both endpoints. Never look up a system PID. */
static int helper_usage(int fd, int marker, const char *point) {
    prusage_t usage;
    char buf[160];
    if(ioctl(fd,PIOCUSAGE,&usage)<0){perror("private service usage");return 9;}
    int n=sprintf(buf,"\nhelper251 %s %lu %lu %lu %lu %lu %lu\n",point,
        MS(usage.pr_rtime), MS(usage.pr_utime), MS(usage.pr_stime),
        usage.pr_sysc, usage.pr_minf, usage.pr_majf);
    return write(marker,buf,n)==n ? 0 : 9;
}

static int sample(int argc,char **argv){
    char name[64];
    prstatus_t st;
    prpsinfo_t info;
    prusage_t usage;
    unsigned interval=getenv("SST251_SAMPLE_1S") ? 1 : 5;
    const char *phase=getenv("SST251_PHASE_MARKS");
    const char *details=getenv("SST251_PROCESS_DETAIL");
    int marker=-1;
    unsigned seq=0;
    long kb=sysconf(_SC_PAGESIZE)/1024;
    if((argc!=2 && argc!=3) || atoi(argv[1])<=0 || kb<=0) return 2;
    sprintf(name,"/proc/%d",atoi(argv[1]));
    int fd=open(name,O_RDONLY);
    if(fd<0){perror(name);return 1;}
    if(phase && phase[0]=='1' && !phase[1]){
        marker=open("/dev/cua/a",O_WRONLY|O_NOCTTY);
        if(marker<0){perror("phase serial");return 3;}
    }
    if(details && (marker<0 || strcmp(details,"1")!=0))return 8;
#ifdef SST251_TRACE_SERVICES
    int activity=-1;
    const char *trace=getenv("SST251_UNO");
    if(trace && !strcmp(trace,"1")){
        if(marker<0)return 10;
        activity=open("activity251",O_WRONLY|O_APPEND);
        if(activity<0){perror("service trace");return 10;}
    }
#endif
    int helper=-1;
    if(argc==3){
        if(!details || atoi(argv[2])<=0 || atoi(argv[2])==atoi(argv[1]))return 9;
        sprintf(name,"/proc/%d",atoi(argv[2]));
        helper=open(name,O_RDONLY);
        if(helper<0 || ioctl(helper,PIOCPSINFO,&info)<0 ||
           info.pr_ppid!=getppid() || info.pr_pid!=atoi(argv[2]) ||
           strcmp(info.pr_fname,"prngd")!=0){
            fputs("expected private prngd child\n",stderr);
            return 9;
        }
        if(helper_usage(helper,marker,"begin"))return 9;
        sprintf(name,"/proc/%d",atoi(argv[1]));
    }
    puts("epoch rssKiB virtKiB brkKiB userMs sysMs minor major");
    for(;;){
        if(ioctl(fd,PIOCPSINFO,&info)<0 || ioctl(fd,PIOCSTATUS,&st)<0 ||
           ioctl(fd,PIOCUSAGE,&usage)<0){
            if(marker>=0 && seq && (errno==ENOENT || errno==ESRCH))
                return helper<0 ? 0 : helper_usage(helper,marker,"end");
            perror(name);return 1;
        }
        printf("%ld %ld %ld %lu %lu %lu %lu %lu\n",(long)time(0),info.pr_rssize*kb,
          info.pr_size*kb,st.pr_brksize/1024UL,MS(usage.pr_utime),MS(usage.pr_stime),
          usage.pr_minf,usage.pr_majf);
        if(fflush(stdout)!=0)return 4;
        if(marker>=0){
            /* Use the same PIOCUSAGE snapshot and the same serial write.
               These are cumulative process counts, not vmstat rates. */
            char buf[128];
            int n=0;
            ++seq;
#ifdef SST251_TRACE_SERVICES
            if(activity>=0){
                int len=sprintf(buf,"uno251 tick %u\n",seq);
                if(write(activity,buf,len)!=len)return 10;
            }
#endif
            if(details)
                n=sprintf(buf,"\nprocess251 %u %lu %lu %lu %lu %lu",seq,
                    usage.pr_sysc,usage.pr_inblk,usage.pr_oublk,
                    usage.pr_vctx,usage.pr_ictx);
            n+=sprintf(buf+n,"\nwatch251 %u\n",seq);
            if(write(marker,buf,n)!=n)return 5;
        }
        sleep(interval);
    }
}

int main(int argc,char **argv){
    const char *phase=getenv("SST251_PHASE_MARKS");
    if(argc==2 && !strcmp(argv[1],"--available")){
        long size=sysconf(_SC_PAGESIZE);
        long total=sysconf(_SC_PHYS_PAGES);
        long available=sysconf(_SC_AVPHYS_PAGES);
        if(size<=0 || size%1024 || total<=0 || available<0 || available>total){
            fprintf(stderr,"watch251 invalid page counts %ld %ld %ld\n",size,total,available);
            return 7;
        }
        if(printf("\navailable251 %ld %ld %ld\n",size,total,available)<0 ||
           fflush(stdout)!=0)return 8;
        return 0;
    }
    int status=sample(argc,argv);
    if(phase && phase[0]=='1' && !phase[1]){
        /* The launcher creates a private working directory for every run.
           Publish only when no more rows or markers can be written. */
        char buf[48];
        int fd,n;
        if(fclose(stdout)!=0 && status==0)status=4;
        fd=open("watch.tmp",O_CREAT|O_EXCL|O_WRONLY,0600);
        if(fd<0){perror("watch.tmp");return 6;}
        n=sprintf(buf,"%ld %d\n",(long)getpid(),status);
        if(write(fd,buf,n)!=n || close(fd)!=0 ||
           rename("watch.tmp","watch.done")!=0){
            perror("publish watch.done");
            return 6;
        }
    }
    return status;
}
