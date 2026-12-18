#include <signal.h>
#include <ucontext.h>
#include <dlfcn.h>
#include <unistd.h>
static void failure(int sig,siginfo_t* si,void* ctx) {
 auto regs=static_cast<ucontext_t*>(ctx)->uc_mcontext.gregs;
 Dl_info info{};
 void* pc=(void*)regs[REG_PC];
 dladdr(pc,&info);
 printf("signal=%d addr=%p pc=%p module=%s offset=%lx\n",sig,si->si_addr,pc,info.dli_fname?info.dli_fname:"?",(unsigned long)pc-(unsigned long)info.dli_fbase);
 _exit(100+sig);
}
static void diagnostic() {
 struct sigaction act{};
 act.sa_sigaction=failure;
 act.sa_flags=SA_SIGINFO;
 sigemptyset(&act.sa_mask);
 sigaction(SIGBUS,&act,nullptr);
 sigaction(SIGSEGV,&act,nullptr);
 sigaction(SIGILL,&act,nullptr);
}
