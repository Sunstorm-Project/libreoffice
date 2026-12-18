#ifndef SST_RW251_H
#define SST_RW251_H
#include <pthread.h>
#include <synch.h>
/* Solaris 2.5.1 only. Never substitute these for newer system declarations. */
#ifndef PTHREAD_RWLOCK_INITIALIZER
typedef rwlock_t pthread_rwlock_t;
typedef struct sst_unsupported_rwattr pthread_rwlockattr_t;
#define PTHREAD_RWLOCK_INITIALIZER DEFAULTRWLOCK
#ifdef __cplusplus
extern "C" {
#endif
int pthread_rwlock_init(pthread_rwlock_t *, const pthread_rwlockattr_t *);
int pthread_rwlock_destroy(pthread_rwlock_t *);
int pthread_rwlock_rdlock(pthread_rwlock_t *);
int pthread_rwlock_wrlock(pthread_rwlock_t *);
int pthread_rwlock_tryrdlock(pthread_rwlock_t *);
int pthread_rwlock_trywrlock(pthread_rwlock_t *);
int pthread_rwlock_unlock(pthread_rwlock_t *);
#ifdef __cplusplus
}
#endif
#endif
#endif
