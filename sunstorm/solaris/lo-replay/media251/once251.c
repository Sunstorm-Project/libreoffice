#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int sst251_invocation(const char *);
int main(int argc,char **argv) {
    if(argc!=2 || sst251_invocation(argv[0]))return 1;
    void *h=dlopen(argv[1],RTLD_LAZY|RTLD_GLOBAL);
    if(!h){puts(dlerror());return 2;}
    void (*init)(int*)=(void(*)(int*))dlsym(h,"u_init_78");
    if(!init){puts(dlerror());return 3;}
    int status=0;
    puts("before u_init");fflush(stdout);
    init(&status);
    printf("u_init status %d\n",status);
    return status>0;
}
