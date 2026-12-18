#include <stdio.h>
#include <time.h>
#include <sched.h>
#include <semaphore.h>
#include <sys/types.h>
#include <netinet/in.h>
#include <errno.h>
extern int inet_aton(const char *,struct in_addr *);
#define CHECK(expr) do { if (!(expr)) {printf("FAIL line %d errno %d\n",__LINE__,errno);return 1;} }while(0)
int main(void){
 struct in_addr x;
 struct timespec t={0,20000000},a,b;
 sem_t sem;
 char *good[]={"127.0.0.1","127.1","0x7f.0.1","0177.0.0.1","0x7f000001"};
 char *bad[]={"","1.","1.2.3.256","256.1","1.2.3.4.5","4294967296","-1","09","1.2x"};
 int i;
 for(i=0;i<5;i++)CHECK(inet_aton(good[i],&x) && ntohl(x.s_addr)==0x7f000001UL);
 CHECK(inet_aton("255.255.255.255",&x) && ntohl(x.s_addr)==0xffffffffUL);
 for(i=0;i<9;i++)CHECK(!inet_aton(bad[i],&x) && ntohl(x.s_addr)==0xffffffffUL);
 puts("ipv4 OK");
 CHECK(clock_gettime(CLOCK_REALTIME,&a)==0);
 CHECK(nanosleep(&t,0)==0);
 CHECK(clock_gettime(CLOCK_REALTIME,&b)==0);
 CHECK(b.tv_sec>a.tv_sec || (b.tv_sec==a.tv_sec && b.tv_nsec>a.tv_nsec));
 CHECK(sched_yield()==0);
 puts("clock sleep yield OK");
 CHECK(sem_init(&sem,0,1)==0);
 CHECK(sem_trywait(&sem)==0);
 CHECK(sem_trywait(&sem)==-1 && errno==EAGAIN);
 CHECK(sem_post(&sem)==0);
 CHECK(sem_wait(&sem)==0);
 CHECK(sem_destroy(&sem)==0);
 puts("semaphore OK");
 return 0;
}
