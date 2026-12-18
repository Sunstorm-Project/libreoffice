#include "mutex251.h"
#include <stdio.h>
#include <errno.h>
#include <thread.h>
#ifdef printf
#undef printf
extern int printf(const char *, ...);
#endif
static pthread_mutex_t normal=PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t zero;
static pthread_mutex_t m;
static int busy,wrong;
static void *probe(void *arg) {
    busy=pthread_mutex_trylock(&m);
    if(!busy) pthread_mutex_unlock(&m);
    wrong=pthread_mutex_unlock(&m);
    return 0;
}
static void *waiter(void *arg) {
    busy=pthread_mutex_lock(&m);
    if(!busy) wrong=pthread_mutex_unlock(&m);
    return 0;
}
#define CHECK(x) do { if(!(x)) {printf("mutex FAIL line=%d\n",__LINE__);return 1;} } while(0)
int main(void)
{
    pthread_mutexattr_t a;
    int t;
    thread_t th;
    CHECK(!pthread_mutexattr_init(&a));
    CHECK(!pthread_mutexattr_gettype(&a,&t) && t==0);
    CHECK(!pthread_mutex_init(&m,&a));
    pthread_mutex_t *locks[]={&zero,&normal,&m};
    for(int i=0;i<3;++i) {
        CHECK(!pthread_mutex_lock(locks[i]));
        CHECK(pthread_mutex_trylock(locks[i])==EBUSY);
        CHECK(!pthread_mutex_unlock(locks[i]));
        CHECK(!pthread_mutex_destroy(locks[i]));
    }
    CHECK(pthread_mutexattr_settype(&a,99)==EINVAL);
    CHECK(!pthread_mutexattr_settype(&a,PTHREAD_MUTEX_RECURSIVE));
    CHECK(!pthread_mutexattr_gettype(&a,&t) && t==4);
    CHECK(!pthread_mutex_init(&m,&a));
    CHECK(!pthread_mutexattr_destroy(&a));
    CHECK(!pthread_mutex_lock(&m));
    CHECK(!pthread_mutex_lock(&m));
    CHECK(!pthread_mutex_trylock(&m));
    for(int i=0;i<2;++i) {
        CHECK(!pthread_mutex_unlock(&m));
        CHECK(!thr_create(0,0,probe,0,0,&th));
        CHECK(!thr_join(th,0,0));
        CHECK(busy==EBUSY && wrong==EPERM);
    }
    CHECK(pthread_mutex_destroy(&m)==EBUSY);
    CHECK(!thr_create(0,0,waiter,0,0,&th));
    thr_yield();
    CHECK(!pthread_mutex_unlock(&m));
    CHECK(!thr_join(th,0,0));
    CHECK(!busy && !wrong);
    CHECK(!pthread_mutex_destroy(&m));
    CHECK(!pthread_mutexattr_init(&a));
    CHECK(!pthread_mutexattr_gettype(&a,&t) && !t);
    CHECK(!pthread_mutexattr_settype(&a,PTHREAD_MUTEX_ERRORCHECK));
    CHECK(!pthread_mutex_init(&m,&a));
    CHECK(!pthread_mutex_lock(&m));
    CHECK(pthread_mutex_lock(&m)==EDEADLK);
    CHECK(!pthread_mutex_unlock(&m));
    CHECK(!pthread_mutex_destroy(&m));
    CHECK(!pthread_mutexattr_destroy(&a));
    puts("mutex default recursive contention errorcheck OK");
    return 0;
}
