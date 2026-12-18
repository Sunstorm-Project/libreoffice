#ifndef MUTEX251_H
#define MUTEX251_H
#include <pthread.h>
#ifndef PTHREAD_MUTEX_RECURSIVE
#define PTHREAD_MUTEX_NORMAL 0
#define PTHREAD_MUTEX_DEFAULT 0
#define PTHREAD_MUTEX_ERRORCHECK 2
#define PTHREAD_MUTEX_RECURSIVE 4
#ifdef __cplusplus
extern "C" {
#endif
int pthread_mutexattr_settype(pthread_mutexattr_t *,int);
int pthread_mutexattr_gettype(const pthread_mutexattr_t *,int *);
#ifdef __cplusplus
}
#endif
#endif
#endif
