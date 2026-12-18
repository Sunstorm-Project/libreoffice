#include <stddef.h>
#include <pthread.h>
#ifdef SOL7
#define F __pthread_mutex_flags
#define L __pthread_mutex_lock
#define D __pthread_mutex_data
_Static_assert(PTHREAD_MUTEX_RECURSIVE==4 && PTHREAD_MUTEX_ERRORCHECK==2 && PTHREAD_MUTEX_NORMAL==0,"types");
#else
#define F pthread_mutex_flags
#define L pthread_mutex_lock
#define D pthread_mutex_data
#endif
_Static_assert(sizeof(pthread_mutex_t)==24 && _Alignof(pthread_mutex_t)==8,"mutex");
_Static_assert(sizeof(pthread_mutexattr_t)==4 && _Alignof(pthread_mutexattr_t)==4,"attributes");
_Static_assert(offsetof(pthread_mutex_t,F)==0 && offsetof(pthread_mutex_t,L)==8 && offsetof(pthread_mutex_t,D)==16,"storage");
const pthread_mutex_t init __attribute__((section(".staticlock"))) = PTHREAD_MUTEX_INITIALIZER;
