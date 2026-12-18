#include <sys/types.h>
#include <sys/procfs.h>
#include <sys/auxv.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stddef.h>
extern long syscall(int,...);
_Static_assert(sizeof(auxv_t)==8,"SPARC 32");
size_t sst251_aux(void *out,size_t cap) {
    char path[40];
    int count=0;
    sprintf(path,"/proc/%ld",(long)getpid());
    int fd=syscall(SYS_open,path,O_RDONLY,0);
    if(fd<0) return 0;
    int ok=syscall(SYS_ioctl,fd,PIOCNAUXV,&count)==0 &&
        count>0 && (size_t)count<=cap/sizeof(auxv_t) &&
        syscall(SYS_ioctl,fd,PIOCAUXV,out)==0;
    syscall(SYS_close,fd);
    return ok ? count*sizeof(auxv_t):0;
}
