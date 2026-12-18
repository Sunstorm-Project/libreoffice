/* Solaris 2.5.1 libposix4 forwards the underlying sema_trywait EBUSY.
   Link with -Wl,--wrap=sem_trywait for POSIX callers expecting EAGAIN. */
#include <semaphore.h>
#include <errno.h>
extern int __real_sem_trywait(sem_t *);
int __wrap_sem_trywait(sem_t *sem) {
    int rc = __real_sem_trywait(sem);
    if (rc == -1 && errno == EBUSY) errno = EAGAIN;
    return rc;
}
