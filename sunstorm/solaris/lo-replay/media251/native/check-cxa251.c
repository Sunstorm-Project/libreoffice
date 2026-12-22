/* SPDX-License-Identifier: MPL-2.0 */
/* Compile against either the archived or patched libsolcompat source.
 * Keep the host C++ runtime's own termination hooks independent. */
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void (*finish)(void);
static unsigned blocks, peak, fail_allocation, fail_hook;
static int hook(void (*func)(void))
{
    if (fail_hook)
        return 1;
    assert(!finish);
    finish = func;
    return 0;
}
static void *reserve(size_t size)
{
    if (fail_allocation)
        return NULL;
    void *p = malloc(size);
    assert(p);
    if (++blocks > peak)
        peak = blocks;
    return p;
}
static void release(void *p)
{
    assert(blocks && p);
    --blocks;
    free(p);
}
#define __cxa_atexit test_register
#define __cxa_finalize test_finalize
#define atexit hook
#define malloc reserve
#define free release
#include HANDLERS
#undef free
#undef malloc
#undef atexit
#undef __cxa_finalize
#undef __cxa_atexit

enum { limit = 12000, workers = 4, each = 600 };
static int dsos[5], values[limit], order[limit];
static unsigned calls;
static pthread_mutex_t record_lock = PTHREAD_MUTEX_INITIALIZER;

static void record(void *arg)
{
    pthread_mutex_lock(&record_lock);
    assert(calls < limit);
    order[calls++] = *(int *)arg;
    pthread_mutex_unlock(&record_lock);
}

static void nested(void *p)
{
    record(p);
    assert(!test_register(record, &values[7], &dsos[1]));
    test_finalize(&dsos[2]);
    assert(!test_register(record, &values[8], &dsos[1]));
}

static void *add_thread(void *p)
{
    int k = *(int *)p;
    for (int i = 0; i < each; ++i)
        assert(!test_register(record, &values[k*each+i], &dsos[k]));
    return NULL;
}

static void *run_thread(void *p)
{
    test_finalize(p);
    return NULL;
}

static void parallel(void)
{
    pthread_t threads[workers];
    calls = 0;
    for (int k = 0; k < workers; ++k)
        assert(!pthread_create(&threads[k], NULL, add_thread, &values[k]));
    for (int k = 0; k < workers; ++k)
        assert(!pthread_join(threads[k], NULL));
    for (int k = 0; k < workers; ++k)
        assert(!pthread_create(&threads[k], NULL, run_thread, &dsos[k]));
    for (int k = 0; k < workers; ++k)
        assert(!pthread_join(threads[k], NULL));
    int left[workers];
    for (int k = 0; k < workers; ++k)
        left[k] = each;
    assert(calls == each * workers);
    for (unsigned i = 0; i < calls; ++i) {
        int k = order[i]/each;
        assert(k >= 0 && k < workers && order[i]%each == --left[k]);
    }
    assert(!blocks);
}

int main(int argc, char **argv)
{
    (void)reserve;
    (void)release;
    for (int i = 0; i < limit; ++i)
        values[i] = i;
    if (argc == 2 && !strcmp(argv[1], "volume")) {
        for (int i = 0; i < limit; ++i) {
            if (test_register(record, &values[i], &dsos[i%5])) {
                printf("first rejected registration %d\n", i+1);
                return 42;
            }
        }
        assert(finish);
        finish();
        finish();
        assert(calls == limit && !blocks);
        for (int i = 0; i < limit; ++i)
            assert(order[i] == limit-i-1);
        printf("%u reverse order callbacks, peak %u blocks, %u retained\n",
               calls, peak, blocks);
        return 0;
    }
    assert(argc == 1);
    fail_hook = 1;
    assert(test_register(record,&values[1],NULL) && !finish && !blocks);
    fail_hook = 0;
    assert(!test_register(record,&values[0],NULL) && finish);
    fail_allocation = 1;
    int n = 1;
    while (n < limit && !test_register(record,&values[n],NULL))
        ++n;
    assert(n < limit && n > 1);
    fail_allocation = 0;
    assert(!test_register(record,&values[n],NULL));
    finish();
    assert(calls == (unsigned)n+1 && !blocks);
    for (int i = 0; i <= n; ++i)
        assert(order[i] == n-i);
    calls = 0;
    assert(!test_register(record,&values[1],&dsos[1]));
    assert(!test_register(record,&values[2],&dsos[2]));
    assert(!test_register(nested,&values[3],&dsos[1]));
    test_finalize(&dsos[1]);
    finish();
    assert(calls == 5 && !memcmp(order,(int[]){3,2,8,7,1},5*sizeof(int)));

    for (int round = 0; round < 32; ++round) {
        calls = 0;
        for (int i = 0; i < 1600; ++i)
            assert(!test_register(record, &values[i], &dsos[i%2]));
        unsigned held = blocks;
        test_finalize(&dsos[1]);
        test_finalize(&dsos[1]);
        assert(calls == 800 && blocks < held);
        for (int i = 0; i < 400; ++i)
            assert(!test_register(record, &values[1600+i], &dsos[3]));
        finish();
        assert(calls == 2000 && !blocks);
        for (int i = 0; i < 800; ++i) {
            assert(order[i] == 1599-2*i);
            assert(order[1200+i] == 1598-2*i);
        }
        for (int i = 0; i < 400; ++i)
            assert(order[800+i] == 1999-i);
        parallel();
    }
    puts("Registration failures, retry, recursive callbacks, mixed DSOs, reuse and threads passed");
}
