// Diagnostic executable only. Track sampled C allocation sites using fixed storage.
#include <sal/main.h>
#include <synch.h>
#include <thread.h>
#include <unistd.h>
#include <fcntl.h>
#include <dlfcn.h>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <new>
#include <stdint.h>
extern "C" int soffice_main();
namespace {
mutex_t lock=DEFAULTMUTEX;
struct Site {void* pc; unsigned live,blocks;};
struct Item {void* ptr; unsigned weight,site;};
static Site sites[8192], snapshot[8192];
static Item items[131072];
unsigned rng=91,miss,peak,total,count,taken,discarded;
bool ready=false,printing=false;
unsigned hashptr(void* p){return unsigned((uintptr_t(p)>>2)*2654435761u);}
static Site livecopy[8192];
static unsigned long long cumulative,duplicates;
static unsigned biggest;
static void report(FILE* f,Site *data,char kind){
 for(int i=0;i<8192;i++){
  auto &s=data[i]; if(!s.live)continue;
  Dl_info info={};dladdr(s.pc,&info);
  const char *n=info.dli_fname?info.dli_fname:"unknown";
  auto slash=strrchr(n,'/');
  fprintf(f,"%c %u %u %s %lx\n",kind,s.live,s.blocks,slash?slash+1:n,
          (unsigned long)(uintptr_t(s.pc)-uintptr_t(info.dli_fbase)));
 }
}
void record(void *p,size_t n,void* pc){
 if(!p||!ready)return;
 mutex_lock(&lock);count++;cumulative+=n; if(n>biggest)biggest=n;
 rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
 if(n<4096 && (rng&31)){mutex_unlock(&lock);return;}
 unsigned weight=n>=4096?n:n*32;
 auto j=hashptr(pc)>>19;
 unsigned iter=0;
 while(sites[j].pc && sites[j].pc!=pc && ++iter<8192)j=(j+1)&8191;
 unsigned i=hashptr(p)>>15,step=0;
 while(items[i].ptr && items[i].ptr!=(void*)1 && ++step<256)i=(i+1)&131071;
 if(iter>=8192||step>=256){miss++;mutex_unlock(&lock);return;}
 items[i]={p,weight,j};sites[j].pc=pc;sites[j].live+=weight;sites[j].blocks++;total+=weight;taken++;
 if(!printing&&total>peak+524288u){
  printing=true;peak=total;memcpy(snapshot,sites,sizeof sites);
  printing=false;
 }
 mutex_unlock(&lock);
}
void release(void* p){
 if(!p)return;
 if(ready){
  mutex_lock(&lock);
  unsigned i=hashptr(p)>>15;
  for(int t=0;t<256&&items[i].ptr;t++,i=(i+1)&131071){
   if(items[i].ptr==p){
    auto &s=sites[items[i].site];s.live-=items[i].weight;s.blocks--;
    total-=items[i].weight;items[i].ptr=(void*)1;discarded++;break;
   }
  }
  mutex_unlock(&lock);
 }

}
}

#include <unistd.h>
namespace {
decltype(&malloc) real_malloc;
decltype(&calloc) real_calloc;
decltype(&free) real_free;
decltype(&realloc) real_realloc;
void resolve(){
 static bool resolving=false;
 if(resolving)_exit(90);
 resolving=true;
 real_malloc=(decltype(real_malloc))dlsym(RTLD_NEXT,"malloc");
 real_free=(decltype(real_free))dlsym(RTLD_NEXT,"free");
 real_calloc=(decltype(real_calloc))dlsym(RTLD_NEXT,"calloc");
 real_realloc=(decltype(real_realloc))dlsym(RTLD_NEXT,"realloc");
 if(!real_malloc||!real_calloc||!real_free||!real_realloc)_exit(91);
 resolving=false;
}
}
extern "C" void* malloc(size_t n) noexcept {
 if(!real_malloc)resolve();
 void *p=real_malloc(n);
 record(p,n,__builtin_return_address(0));return p;
}
extern "C" void free(void *p) noexcept {
 if(!p)return;
 if(!real_free)resolve();
 release(p);real_free(p);
}
extern "C" void* realloc(void* p,size_t n) noexcept {
 if(!real_realloc)resolve();
 void *r=real_realloc(p,n);
 if(r||!n)release(p); if(r && r!=p)release(r);
 record(r,n,__builtin_return_address(0));return r;
}

// Solaris libc calloc calls the public malloc. Reattribute the block once.
extern "C" void* calloc(size_t a,size_t b) noexcept {
 if(!real_calloc)resolve();
 void *p=real_calloc(a,b);
 if(p){release(p);record(p,a*b,__builtin_return_address(0));}return p;
}
#define TRACKNEW if(!real_malloc)resolve(); void *p=real_malloc(n?n:1);if(!p)throw std::bad_alloc();record(p,n,__builtin_return_address(0));return p
void *operator new(size_t n){TRACKNEW;}
void *operator new[](size_t n){TRACKNEW;}
void operator delete(void*p) noexcept {free(p);}
void operator delete[](void*p) noexcept {free(p);}
void operator delete(void*p,size_t) noexcept {free(p);}
void operator delete[](void*p,size_t) noexcept {free(p);}
static void* watch(void*){
 const char* dir=getenv("SST_TRACE_DIR");
 if(!dir)return nullptr;
 char path[512],out[512];
 for(int j=1;j<=6;j++){
  snprintf(path,sizeof path,"%s/ask%d",dir,j);
  while(access(path,F_OK))sleep(1);
  snprintf(out,sizeof out,"%s/result%d",dir,j);
  FILE* f=fopen(out,"w"); if(!f)return nullptr;
  mutex_lock(&lock);
  memcpy(livecopy,sites,sizeof sites);
  auto now=total,high=peak,calls=count,m=miss,large=biggest;printing=true;
  mutex_unlock(&lock);
  fprintf(f,"STAT %u %u %u %u %u\n",now,high,calls,m,large);
  report(f,livecopy,'L');report(f,snapshot,'P');fclose(f);
  mutex_lock(&lock);peak=total;memcpy(snapshot,sites,sizeof sites);biggest=0;printing=false;mutex_unlock(&lock);
  snprintf(path,sizeof path,"%s/done%d",dir,j);
  int fd=open(path,O_CREAT|O_WRONLY,0600);if(fd>=0)close(fd);
 }
 return nullptr;
}
SAL_IMPLEMENT_MAIN(){
 if(!real_malloc)resolve();
 ready=true;
 if(thr_create(nullptr,0,watch,nullptr,THR_DETACHED,nullptr))return 92;
 return soffice_main();
}
