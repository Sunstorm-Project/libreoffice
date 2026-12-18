/* Private Solaris 2.5.1 SPARC V7 diagnostic only. The SDK libc exports
   sbrk as a weak alias of _sbrk and calls _sbrk via its PLT from _morecore.
   Never use stdio or loader calls in the allocator's critical section. */
#include <sys/types.h>
#include <sys/frame.h>
#include <unistd.h>
#include <time.h>
#include <stdio.h>
#include <dlfcn.h>
#ifndef FRAMES
#define FRAMES 22
#endif
#define EVENTS 48
struct event { unsigned when, amount, count, pc[FRAMES]; };
static struct event events[EVENTS];
static unsigned used, reported;
void *_sbrk(int amount) {
    void *result=sbrk(amount);
    if (amount>=131072 && result!=(void*)-1 && used<EVENTS) {
        struct frame *f;
        struct event *e=&events[used++];
        unsigned i=0;
        e->when=(unsigned)time(0);
        e->amount=(unsigned)amount;
        __asm__ volatile("ta 3\n\tmov %%fp,%0":"=r"(f)::"memory");
        while(f && i<FRAMES) {
            struct frame *next=f->fr_savfp;
            e->pc[i++]=(unsigned)f->fr_savpc;
            if ((unsigned)next<=(unsigned)f || ((unsigned)next&7) ||
                (unsigned)next-(unsigned)f>131072) break;
            f=next;
        }
        e->count=i;
    }
    return result;
}
/* Invoke on the input thread, outside malloc, while Calc is still mapped. */
void growth251_dump(void) {
    unsigned limit=used;
    fprintf(stderr,"growth251 total=%u\n",limit);
    while(reported<limit) {
        struct event *e=&events[reported++];
        unsigned i;
        fprintf(stderr,"growth251 epoch=%u bytes=%u",e->when,e->amount);
        for(i=0;i<e->count;i++) {
            Dl_info info;
            if(dladdr((void*)e->pc[i],&info) && info.dli_fname) {
                const char *p=info.dli_fname,*name=p;
                while(*p) if(*p++=='/') name=p;
                fprintf(stderr," %s+%x",name,e->pc[i]-(unsigned)info.dli_fbase);
            } else fprintf(stderr," unknown");
        }
        fputc('\n',stderr);
    }
    fflush(stderr);
}
