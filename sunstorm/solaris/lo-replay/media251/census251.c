/* Diagnostic only. No heap allocation while holding the bookkeeping lock. */
#include <sys/types.h>
#include <thread.h>
#include <synch.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <time.h>

#define CAP 262144u
#define BUCKETS 65536u
#define SITES 32768u
struct block { void *p,*pc; unsigned bytes,next; };
struct site { void *pc; unsigned bytes,blocks; };
static struct block blocks[CAP];
static struct site sites[SITES];
static unsigned heads[BUCKETS], spare, high, lost, calls, active, max_live;
static unsigned long live, peak;
static mutex_t lock=DEFAULTMUTEX;
static void *(*alloc_fn)(size_t), *(*zero_fn)(size_t,size_t), *(*resize_fn)(void*,size_t);
static void *(*new_fn)(size_t), *(*array_fn)(size_t);
static void (*free_fn)(void *);
static int resolving,ready;

static void resolve(void){
    if(resolving) _exit(90);
    resolving=1;
    alloc_fn=dlsym(RTLD_NEXT,"malloc");
    zero_fn=dlsym(RTLD_NEXT,"calloc");
    resize_fn=dlsym(RTLD_NEXT,"realloc");
    free_fn=dlsym(RTLD_NEXT,"free");
    new_fn=dlsym(RTLD_NEXT,"_Znwj");
    array_fn=dlsym(RTLD_NEXT,"_Znaj");
    if(!alloc_fn||!zero_fn||!resize_fn||!free_fn) _exit(91);
    resolving=0;
}
static unsigned hash(void *p){return ((unsigned long)p>>2)*2654435761u;}
static void note(void *p,size_t n,void *pc){
    if(!ready || !p)return;
    int saved=errno;
    unsigned b=hash(p)>>16;
    mutex_lock(&lock);
    unsigned *where=&heads[b],i;
    while(*where && blocks[*where].p!=p) where=&blocks[*where].next;
    i=*where;
    if(i) {
        live-=blocks[i].bytes;
        if(!pc){
            *where=blocks[i].next;
            blocks[i].p=NULL;
            blocks[i].next=spare;
            spare=i;
            active--;
        }
    } else if(pc){
        if(spare){i=spare;spare=blocks[i].next;}
        else if(high<CAP-1)i=++high;
        else lost++;
        if(i){blocks[i].p=p;blocks[i].next=0;*where=i;active++;}
    }
    if(i && pc){
        blocks[i].bytes=n;blocks[i].pc=pc;
        live+=n;calls++;
        if(live>peak)peak=live;
        if(active>max_live)max_live=active;
    }
    mutex_unlock(&lock);
    errno=saved;
}
#define TRACK(n) note(p,n,__builtin_return_address(0));return p
void *malloc(size_t n){if(!alloc_fn)resolve();void *p=alloc_fn(n);TRACK(n);}
void *calloc(size_t n,size_t s){if(!zero_fn)resolve();void *p=zero_fn(n,s);TRACK(n*s);}
void free(void *p){if(!free_fn)resolve();note(p,0,NULL);free_fn(p);}
void *realloc(void *old,size_t n){
    if(!resize_fn)resolve();
    void *p=resize_fn(old,n);
    if(old!=p && (p||!n))note(old,0,NULL);
    TRACK(n);
}
/* Delegate to the real C++ allocator, then attribute nested malloc to its caller. */
void *_Znwj(size_t n){if(!new_fn)resolve();if(!new_fn)_exit(92);void *p=new_fn(n);TRACK(n);}
void *_Znaj(size_t n){if(!array_fn)resolve();if(!array_fn)_exit(93);void *p=array_fn(n);TRACK(n);}

static void *sample(void *arg){
    unsigned i,j,hist[18]={0},sizes[18]={0};
    sleep(65);
    mutex_lock(&lock);
    unsigned count=active,miss=lost,recorded=calls,top=max_live;
    unsigned long bytes=live,maxbytes=peak;
    for(i=1;i<=high;i++)if(blocks[i].p){
        unsigned n=blocks[i].bytes,k=0;
        while(k<17 && n>(1u<<k))k++;
        hist[k]++;sizes[k]+=n;
        unsigned pos=hash(blocks[i].pc)>>17;
        for(j=0;j<SITES;j++,pos=(pos+1)&(SITES-1)){
            struct site *s=&sites[pos];
            if(!s->pc || s->pc==blocks[i].pc){
                s->pc=blocks[i].pc;
                s->bytes+=n;s->blocks++;
                break;
            }
        }
        if(j==SITES)miss++;
    }
    mutex_unlock(&lock);
    FILE *f=fopen("/dev/cua/a","w");
    if(!f)return NULL;
    fprintf(f,"census %ld live %lu blocks %u peak %lu maxblocks %u records %u missed %u\n",
        (long)time(NULL),bytes,count,maxbytes,top,recorded,miss);
    for(i=0;i<18;i++)fprintf(f,"bucket %u %u %u\n",i,hist[i],sizes[i]);
    for(i=0;i<60;i++){
        struct site *s=sites;
        for(j=1;j<SITES;j++)if(sites[j].bytes>s->bytes)s=sites+j;
        if(!s->bytes)break;
        Dl_info di={0};
        dladdr(s->pc,&di);
        const char *end=di.dli_fname?strrchr(di.dli_fname,'/'):NULL;
        fprintf(f,"site %u %u %s %lx\n",s->bytes,s->blocks,end?end+1:"?",
            (unsigned long)s->pc-(unsigned long)di.dli_fbase);
        s->bytes=0;
    }
    fputs("end census\n",f);
    fclose(f);
    return NULL;
}
void start_sample(void){
    if(!alloc_fn)resolve();
    ready=1;
    if(thr_create(NULL,0,sample,NULL,THR_DETACHED,NULL))_exit(94);
}
