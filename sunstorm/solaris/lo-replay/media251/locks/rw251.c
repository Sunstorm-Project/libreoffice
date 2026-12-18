#include "rw251.h"
#include <errno.h>
int pthread_rwlock_init(pthread_rwlock_t *l, const pthread_rwlockattr_t *a)
{
    if (a) return ENOTSUP;
    return rwlock_init(l, USYNC_THREAD, 0);
}
int pthread_rwlock_destroy(pthread_rwlock_t *l) { return rwlock_destroy(l); }
int pthread_rwlock_rdlock(pthread_rwlock_t *l) { return rw_rdlock(l); }
int pthread_rwlock_wrlock(pthread_rwlock_t *l) { return rw_wrlock(l); }
int pthread_rwlock_tryrdlock(pthread_rwlock_t *l) { return rw_tryrdlock(l); }
int pthread_rwlock_trywrlock(pthread_rwlock_t *l) { return rw_trywrlock(l); }
int pthread_rwlock_unlock(pthread_rwlock_t *l) { return rw_unlock(l); }
