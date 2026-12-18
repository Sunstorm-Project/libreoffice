#include <sys/types.h>
#include <sys/mman.h>
#include <errno.h>
#include <stdio.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>
#define T(x) do {if(!(x)){printf("map fail %d errno %d\n",__LINE__,errno);return 1;}}while(0)
int main(void) {
    long page=sysconf(_SC_PAGESIZE);
    T(page>0);
    char *a=mmap64(0,page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    T(a!=MAP_FAILED && a[page-1]==0);
    memset(a,42,page);
    T(a[0]==42 && !munmap(a,page));
    int f=open("mm.test",O_CREAT|O_RDWR|O_EXCL,0600);
    T(f>=0 && lseek64(f,page,SEEK_SET)==page && write(f,"CHECK",5)==5);
    a=mmap64(0,page,PROT_READ,MAP_PRIVATE,f,page);
    T(a!=MAP_FAILED && !memcmp(a,"CHECK",5) && !munmap(a,page));
    T(mmap64(0,page,PROT_READ,MAP_PRIVATE,f,2147483648LL)==MAP_FAILED && errno==EOVERFLOW);
    T(mmap64(0,page*2,PROT_READ,MAP_PRIVATE,f,2147483648LL-page)==MAP_FAILED && errno==EOVERFLOW);
    T(close(f)==0 && !unlink("mm.test"));
    puts("map anonymous, file offset, overflow OK");
    return 0;
}
