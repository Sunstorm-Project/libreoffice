/* Private Solaris 2.5.1 SPARC V7 heap diagnostic for the SS2 QEMU plugin.
 * Never install in a shipping office tree. No allocation table in the guest. */
#include <sys/types.h>
#include <sys/frame.h>
#include <sys/procfs.h>
#include <sys/ioctl.h>
#include <thread.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>

static void *(*allocate)(size_t), *(*resize)(void *, size_t);
static void (*release)(void *);
static int resolving;
static pid_t target;

static void resolve(void)
{
    if (resolving) _exit(90);
    resolving = 1;
    allocate = dlsym(RTLD_NEXT, "malloc");
    resize = dlsym(RTLD_NEXT, "realloc");
    release = dlsym(RTLD_NEXT, "free");
    if (!allocate || !resize || !release) _exit(91);
    resolving = 0;
}

/* One aligned word store is the commit point. The host reads only this
 * fixed-size request, never the contents of an allocated block. */
struct request { unsigned magic, op, old, ptr, bytes, pc[10]; };
extern void sst_heap_commit(struct request *) __attribute__((visibility("hidden")));
__asm__(".text\n.align 4\nsst_heap_commit:\n"
        "sethi %hi(0x53535400), %g1\n"
        "or %g1, %lo(0x53535400), %g1\n"
        "st %g1, [%o0]\nretl\nnop\n");

static __attribute__((noinline)) void record(unsigned op, void *old, void *ptr, size_t n)
{
    int saved = errno;
    struct request msg = { 0, op, (unsigned)old, (unsigned)ptr, n, {0} };
    if (ptr) {
        /* Flush register windows. Our caller is the interposer, whose
         * saved i7 is the first PC outside the wrapper. */
        struct frame *f;
        __asm__ volatile("ta 3\n\tmov %%fp,%0" : "=r"(f) :: "memory");
        for (unsigned i = 0; f && i < 10; ++i) {
            struct frame *next = f->fr_savfp;
            msg.pc[i] = f->fr_savpc;
            if ((unsigned)next <= (unsigned)f || ((unsigned)next & 7) ||
                (unsigned)next - (unsigned)f > 131072) break;
            f = next;
        }
    }
    sst_heap_commit(&msg);
    errno = saved;
}

#ifdef SST251_STRING_TRACE
static pid_t string_target;

/* Separate diagnostic SAL only. The regular malloc hooks run only for
 * the startup self-test, so the backing pages cannot be counted twice. */
void sst_string_event251(void *p, size_t n, int allocating)
{
    if (p && string_target && string_target == getpid()) {
        if (allocating) record(7, NULL, p, n);
        else record(8, p, NULL, 0);
    }
}
#endif

void *malloc(size_t n)
{
    if (!allocate) resolve();
    void *p = allocate(n);
    if (target && target == getpid() && p) record(1, NULL, p, n);
    return p;
}
void free(void *p)
{
    if (!release) resolve();
    if (target && target == getpid() && p) record(2, p, NULL, 0);
    release(p);
}
void *realloc(void *old, size_t n)
{
    if (!resize) resolve();
    void *p = resize(old, n);
    if (target && target == getpid() && (p || !n)) record(3, old, p, n);
    return p;
}
/* This SDK's calloc calls malloc through its PLT. Exercise the path
 * explicitly so a runtime with different binding is detected. */
static void *images(void *unused)
{
    (void)unused;
    sleep(22);
    char path[48];
    sprintf(path, "/proc/%d", (int)getpid());
    int fd = open(path, O_RDONLY), count = 0;
    if (fd < 0 || ioctl(fd, PIOCNMAP, &count) < 0 || count <= 0 || count > 3500)
        _exit(95);
    static prmap_t maps[4096];
    if (ioctl(fd, PIOCMAP, maps) < 0) _exit(96);
    close(fd);
    for (prmap_t *m = maps; m < maps + 4096 && m->pr_size; ++m) {
        if (!(m->pr_mflags & MA_EXEC) || (m->pr_mflags & MA_WRITE)) continue;
        Dl_info di = {0};
        if (dladdr(m->pr_vaddr, &di) && di.dli_fname) {
            const char *p = strrchr(di.dli_fname, '/');
            fprintf(stderr, "heapmap251 %lx %lx %lx %s\n",
                    (unsigned long)m->pr_vaddr, m->pr_size, (unsigned long)m->pr_off,
                    p ? p+1 : di.dli_fname);
        }
    }
    fprintf(stderr, "heapmap251 end\n");
    fflush(stderr);
    return NULL;
}
void start_heap(void)
{
    if (!allocate) resolve();
    /* Child programs can inherit LD_PRELOAD. Never merge their heaps with
     * the office process, including between fork and exec. */
    char path[48];
    sprintf(path, "/proc/%d", (int)getpid());
    int fd = open(path, O_RDONLY);
    prpsinfo_t info;
    if (fd < 0 || ioctl(fd, PIOCPSINFO, &info) < 0) _exit(97);
    close(fd);
    if (strcmp(info.pr_fname, "soffice.bin")) {
        char line[96];
        int len = sprintf(line, "heapchild251 %.16s\n", info.pr_fname);
        fd = open("/dev/cua/a", O_WRONLY|O_NOCTTY);
        if (fd >= 0) {
            write(fd, line, len);
            close(fd);
        }
        return;
    }
#ifdef SST251_STRING_TRACE
    record(4, NULL, NULL, 1);
#else
    record(4, NULL, NULL, 0);
#endif
    target = getpid();
    void *p = calloc(29, 137);
    if (!p) _exit(92);
    record(5, p, NULL, 3973);
    p = realloc(p, 8123);
    if (!p) _exit(93);
    record(5, p, NULL, 8123);
    free(p);
    record(6, NULL, NULL, 0);
#ifdef SST251_STRING_TRACE
    string_target = target;
    target = 0;
#endif
    if (thr_create(NULL, 0, images, NULL, THR_DETACHED, NULL)) _exit(94);
}
