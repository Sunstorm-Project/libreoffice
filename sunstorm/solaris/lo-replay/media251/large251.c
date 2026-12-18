/* Private SPARC diagnostic. Nested libc calls can report the same pointer twice. */
#include <dlfcn.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <errno.h>
static void *(*m)(size_t), *(*c)(size_t,size_t), *(*r)(void*,size_t);
static int resolving;
static void resolve(void){
    if(resolving) _exit(90);
    resolving=1;
    m=dlsym(RTLD_NEXT,"malloc");
    c=dlsym(RTLD_NEXT,"calloc");
    r=dlsym(RTLD_NEXT,"realloc");
    if(!m||!c||!r) _exit(91);
    resolving=0;
}
static void trace(char op,void *p,size_t n,void *pc){
    int saved=errno;
    Dl_info d={0};
    char buf[300];
    const char *s;
    dladdr(pc,&d);
    s=d.dli_fname?strrchr(d.dli_fname,'/'):NULL;
    sprintf(buf,"large %ld %c %p %lu %.72s+%lx %.72s\n",(long)time(NULL),op,p,
        (unsigned long)n,s?s+1:"?",(unsigned long)pc-(unsigned long)d.dli_fbase,d.dli_sname?d.dli_sname:"?");
    write(2,buf,strlen(buf));
    errno=saved;
}
#define LOG(op) if(p && n>=131072) trace(op,p,n,__builtin_return_address(0)); return p
void *malloc(size_t n){if(!m)resolve(); void *p=m(n); LOG('m');}
void *calloc(size_t a,size_t b){if(!c)resolve(); void *p=c(a,b); size_t n=a*b; LOG('c');}
void *realloc(void *q,size_t n){if(!r)resolve(); void *p=r(q,n); LOG('r');}
