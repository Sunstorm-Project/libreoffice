#include <stddef.h>
#ifdef SOL7
#include <pthread.h>
#define READER __pthread_rwlock_readers
#define TYPE __pthread_rwlock_type
#define MUTEX __pthread_rwlock_pad1
#define RD __pthread_rwlock_pad2
#define WR __pthread_rwlock_pad3
#else
#include "rw251.h"
#define READER readers
#define TYPE type
#define MUTEX pad1
#define RD pad2
#define WR pad3
#endif
_Static_assert(sizeof(pthread_rwlock_t)==64, "storage");
_Static_assert(_Alignof(pthread_rwlock_t)==8, "alignment");
#define CHECK(f,n) _Static_assert(offsetof(pthread_rwlock_t,f)==n,#f)
CHECK(READER,0);
CHECK(TYPE,4);
CHECK(MUTEX,8);
CHECK(RD,32);
CHECK(WR,48);
const pthread_rwlock_t init __attribute__((section(".staticlock"))) = PTHREAD_RWLOCK_INITIALIZER;
