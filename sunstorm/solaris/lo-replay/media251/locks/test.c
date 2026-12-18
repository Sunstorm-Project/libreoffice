#include "rw251.h"
#include <stdio.h>
#include <errno.h>
#include <thread.h>
static pthread_rwlock_t first=PTHREAD_RWLOCK_INITIALIZER;
static int reader;
static int failed;
#define CHECK(x) do { if (!(x)) { failed=__LINE__; return; } } while(0)
static void contend(pthread_rwlock_t *lock)
{
    int rc=pthread_rwlock_tryrdlock(lock);
    if (reader) {
        CHECK(!rc);
        CHECK(!pthread_rwlock_unlock(lock));
    } else CHECK(rc==EBUSY);
    CHECK(pthread_rwlock_trywrlock(lock)==EBUSY);
}
static void *worker(void *arg) { contend(arg); return 0; }
static void test(pthread_rwlock_t *lock)
{
    thread_t t;
    for(reader=0;reader<2;++reader) {
        CHECK(!(reader ? pthread_rwlock_rdlock(lock) : pthread_rwlock_wrlock(lock)));
        CHECK(!thr_create(0,0,worker,lock,0,&t));
        CHECK(!thr_join(t,0,0));
        CHECK(!pthread_rwlock_unlock(lock));
        if(failed) return;
    }
    CHECK(!pthread_rwlock_trywrlock(lock));
    CHECK(!pthread_rwlock_unlock(lock));
    CHECK(!pthread_rwlock_destroy(lock));
}
int main(void)
{
    pthread_rwlock_t other;
    if (pthread_rwlock_init(&other,0)) return 1;
    test(&first);
    if(!failed) test(&other);
    printf("rw251 size=%d align=%d failed_line=%d\n",(int)sizeof other,(int)_Alignof(pthread_rwlock_t),failed);
    return failed!=0;
}
