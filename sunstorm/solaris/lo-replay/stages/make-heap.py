from pathlib import Path
s=Path('../../lo-full/tag-profile.cxx').read_text()
s=s[:s.index('SAL_IMPLEMENT_MAIN()')]
s=s.replace('#include <synch.h>','#include <synch.h>\n#include <thread.h>\n#include <unistd.h>\n#include <fcntl.h>')
s=s[:s.index('void report(')]+'''static Site livecopy[8192];
static unsigned long long cumulative,duplicates;
static unsigned biggest;
static void report(FILE* f,Site *data,char kind){
 for(int i=0;i<8192;i++){
  auto &s=data[i]; if(!s.live)continue;
  Dl_info info={};dladdr(s.pc,&info);
  const char *n=info.dli_fname?info.dli_fname:"unknown";
  auto slash=strrchr(n,'/');
  fprintf(f,"%c %u %u %s %lx\\n",kind,s.live,s.blocks,slash?slash+1:n,
          (unsigned long)(uintptr_t(s.pc)-uintptr_t(info.dli_fbase)));
 }
}
''' +s[s.index('void record('):]
s=s.replace('mutex_lock(&lock);count++;','mutex_lock(&lock);count++;cumulative+=n; if(n>biggest)biggest=n;')
s=s.replace('total>peak+2097152u','total>peak+524288u')
s=s.replace('if(r||!n)release(p);','if(r||!n)release(p); if(r && r!=p)release(r);')
s+=r"""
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
"""
Path('live.cxx').write_text(s)
Path('build-live.sh').write_text(Path('../../lo-full/tag-build.sh').read_text().replace('/out/tag-profile','/out/stages/live'))
Path('repeat.c').write_text(Path('short.c').read_text().replace('if(!strcmp(argv[1],"type"))','if(!strcmp(argv[1],"edit")){tap(XK_x,0);}else if(!strcmp(argv[1],"type"))'))
