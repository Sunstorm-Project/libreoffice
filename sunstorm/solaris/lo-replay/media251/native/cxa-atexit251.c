/* Solaris C++ process and DSO teardown. Retain registration order across
 * libraries and never allocate a whole application's capacity at startup.
 * On 32-bit SPARC a block including both links occupies 1008 bytes. */
#include <pthread.h>
#include <stdlib.h>

enum { capacity = 83 };

struct handler {
    void (*run)(void *);
    void *arg;
    void *dso;
};

struct block {
    struct block *prev, *next;
    unsigned used;
    struct handler entries[capacity];
};

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static struct block first;
static struct block *last = &first;
static int registered;
static unsigned scans;
static int dirty;

void __cxa_finalize(void *dso);

static void cleanup(void)
{
    __cxa_finalize(NULL);
}

int __cxa_atexit(void (*run)(void *), void *arg, void *dso)
{
    int result = -1;
    if (!run)
        return -1;
    pthread_mutex_lock(&lock);
    if (!registered) {
        if (atexit(cleanup) != 0)
            goto done;
        registered = 1;
    }
    if (last->used == capacity) {
        struct block *extra = malloc(sizeof *extra);
        if (!extra)
            goto done;
        extra->prev = last;
        extra->next = NULL;
        extra->used = 0;
        last->next = extra;
        last = extra;
    }
    last->entries[last->used++] = (struct handler){ run, arg, dso };
    result = 0;
done:
    pthread_mutex_unlock(&lock);
    return result;
}

/* Move survivors towards the oldest end only after all scans have left
 * their callbacks. This also reclaims holes left by interleaved DSOs. */
static void compact(int all)
{
    struct block *out = &first;
    unsigned n = 0;
    for (struct block *p = all ? NULL : &first; p; p = p->next) {
        for (unsigned i = 0; i < p->used; ++i) {
            if (!p->entries[i].run)
                continue;
            if (n == capacity) {
                out = out->next;
                n = 0;
            }
            if (out != p || n != i)
                out->entries[n] = p->entries[i];
            ++n;
        }
    }
    while (last != out) {
        struct block *p = last;
        last = last->prev;
        free(p);
    }
    last->next = NULL;
    last->used = n;
    dirty = 0;
}

void __cxa_finalize(void *dso)
{
    pthread_mutex_lock(&lock);
    ++scans;
    /* While any scan is active, entries can only be appended or marked
     * consumed. A destructor may register more objects or finalize a DSO.
     * Restart at the new end only if registrations were appended. */
restart:
    for (struct block *p = last; p; p = p->prev) {
        for (unsigned i = p->used; i; --i) {
            struct handler *entry = &p->entries[i-1];
            if (!entry->run || (dso && entry->dso != dso))
                continue;
            struct handler call = *entry;
            struct block *tail = last;
            unsigned used = tail->used;
            entry->run = NULL;
            dirty = 1;
            pthread_mutex_unlock(&lock);
            call.run(call.arg);
            pthread_mutex_lock(&lock);
            if (last != tail || tail->used != used)
                goto restart;
        }
    }
    if (!--scans && dirty)
        compact(dso == NULL);
    pthread_mutex_unlock(&lock);
}
