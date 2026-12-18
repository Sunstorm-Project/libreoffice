#include <sal/main.h>
#include <osl/pipe.h>
#include <rtl/ustring.h>
#include <pthread.h>
#include <signal.h>
#include <unistd.h>
#include <stdio.h>
extern int sst251_invocation(const char *);
static void *accept_one(void *p){return osl_acceptPipe((oslPipe)p);}
static void timeout(int sig){(void)sig;_exit(99);}
int main(int argc,char **argv){
 char name[64];pthread_t worker;void *result=0;
 if(sst251_invocation(argv[0]))return 2;
 sal_detail_initialize(argc,argv);
 signal(SIGALRM,timeout);alarm(30);
 sprintf(name,"sst-test-%ld",(long)getpid());
 rtl_uString *s=NULL;rtl_uString_newFromAscii(&s,name);
 oslPipe p=osl_createPipe(s,osl_Pipe_CREATE,NULL);
 rtl_uString_release(s);
 if(!p)return 3;
 if(pthread_create(&worker,NULL,accept_one,p))return 4;
 sleep(3);puts("close");fflush(stdout);
 osl_closePipe(p);
 if(pthread_join(worker,&result)||result)return 5;
 alarm(0);osl_releasePipe(p);puts("join OK");
 sal_detail_deinitialize();return 0;
}
