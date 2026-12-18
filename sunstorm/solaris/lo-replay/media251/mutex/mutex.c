/* Diagnostic process-local adapter. Link exactly one copy in the process.
   Wrap all consumers of adapted locks. Native libthread retains normal storage. */
#include "mutex251.h"
#include <synch.h>
#include <thread.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>
typedef pthread_mutex_t M;
typedef pthread_mutexattr_t A;
extern int __real_pthread_mutexattr_destroy(A *);
extern int __real_pthread_mutex_init(M *,const A *);
extern int __real_pthread_mutex_destroy(M *);
extern int __real_pthread_mutex_lock(M *);
extern int __real_pthread_mutex_trylock(M *);
extern int __real_pthread_mutex_unlock(M *);
static mutex_t guard=DEFAULTMUTEX;
typedef struct entry {
    const void *key;
    struct entry *next;
    thread_t owner;
    unsigned depth;
    int type;
} Entry;
static Entry *attrs,*table[64];
static Entry **slot(Entry **head,const void *key)
{
    while (*head && (*head)->key!=key) head=&(*head)->next;
    return head;
}
static Entry **find(M *m) {
    return slot(&table[((unsigned long)m >> 3)&63],m);
}
int __wrap_pthread_mutexattr_settype(A *a,int type)
{
    if (!a || (type!=0 && type!=2 && type!=4)) return EINVAL;
    Entry *fresh=type?calloc(1,sizeof(Entry)):0;
    if(type && !fresh) return ENOMEM;
    if(fresh) {fresh->key=a; fresh->type=type;}
    mutex_lock(&guard);
    Entry **p=slot(&attrs,a),*old=*p;
    if(old) *p=old->next;
    if(fresh) {fresh->next=attrs;attrs=fresh;}
    mutex_unlock(&guard);
    free(old);
    return 0;
}
int __wrap_pthread_mutexattr_gettype(const A *a,int *type)
{
    if(!a || !type) return EINVAL;
    mutex_lock(&guard);
    Entry *e=*slot(&attrs,a);
    *type=e?e->type:0;
    mutex_unlock(&guard);
    return 0;
}
int __wrap_pthread_mutexattr_destroy(A *a)
{
    int r=__real_pthread_mutexattr_destroy(a);
    if(!r) __wrap_pthread_mutexattr_settype(a,0);
    return r;
}
int __wrap_pthread_mutex_init(M *m,const A *a)
{
    int type=0,shared=0;
    if(a) __wrap_pthread_mutexattr_gettype(a,&type);
    if(!type) return __real_pthread_mutex_init(m,a);
    int r=pthread_mutexattr_getpshared(a,&shared);
    if(r) return r;
    if(shared!=PTHREAD_PROCESS_PRIVATE) return ENOTSUP;
    Entry *e=calloc(1,sizeof(*e));
    if(!e) return ENOMEM;
    e->key=m;
    e->type=type;
    r=__real_pthread_mutex_init(m,a);
    if(r) { free(e);return r; }
    mutex_lock(&guard);
    *find(m)=e;
    mutex_unlock(&guard);
    return 0;
}
int __wrap_pthread_mutex_destroy(M *m)
{
    mutex_lock(&guard);
    Entry **p=find(m),*e=*p;
    if(e && e->depth) {mutex_unlock(&guard);return EBUSY;}
    if(e) *p=e->next;
    mutex_unlock(&guard);
    int r=__real_pthread_mutex_destroy(m);
    if(r && e) {
        mutex_lock(&guard);
        *find(m)=e;
        mutex_unlock(&guard);
    } else if(e) free(e);
    return r;
}
static int take(M *m,int attempt)
{
    mutex_lock(&guard);
    Entry *e=*find(m);
    thread_t self=e?thr_self():0;
    if(e && e->depth && e->owner==self) {
        int r=0;
        if(e->type==PTHREAD_MUTEX_ERRORCHECK) r=attempt?EBUSY:EDEADLK;
        else if(e->depth==UINT_MAX) r=EAGAIN;
        else ++e->depth;
        mutex_unlock(&guard);
        return r;
    }
    mutex_unlock(&guard);
    int r=attempt?__real_pthread_mutex_trylock(m):__real_pthread_mutex_lock(m);
    if(!r && e) {
        mutex_lock(&guard);
        e->owner=self;
        e->depth=1;
        mutex_unlock(&guard);
    }
    return r;
}
int __wrap_pthread_mutex_lock(M *m) {return take(m,0);}
int __wrap_pthread_mutex_trylock(M *m) {return take(m,1);}
int __wrap_pthread_mutex_unlock(M *m)
{
    mutex_lock(&guard);
    Entry *e=*find(m);
    if(!e) {mutex_unlock(&guard);return __real_pthread_mutex_unlock(m);}
    int r=0;
    if(!e->depth || e->owner!=thr_self()) r=EPERM;
    else if(e->depth>1) --e->depth;
    else {
        r=__real_pthread_mutex_unlock(m);
        if(!r) e->depth=0;
    }
    mutex_unlock(&guard);
    return r;
}
