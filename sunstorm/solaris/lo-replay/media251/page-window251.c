// SPDX-License-Identifier: MPL-2.0
/* Private 64 MiB development guest only. Keep PIOCOPENPD open across
   reads. The first read establishes the reference-bit baseline. */
#include <sys/types.h>
#include <sys/procfs.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>

enum { CORE, CALC, WRITER, DRAW, BRK, STACK, EXEC, WRITE, OTHER, GROUPS };
static const char *files[] = {"soffice.bin","libsclo.so","libswlo.so","libsdlo.so"};
static struct stat objects[BRK];
static long buffer[65536];
struct count { unsigned long pages, mapped, referenced, modified; };

static int group(int fd, const prasmap_t *map)
{
    struct stat st;
    caddr_t addr = map->pr_vaddr;
    if (map->pr_mflags & MA_STACK) return STACK;
    if (map->pr_mflags & MA_BREAK) return BRK;
    /* A missing backing object is normal for anonymous mappings.
       Never infer file identity from access permissions. */
    int obj = ioctl(fd, PIOCOPENM, &addr);
    if (obj >= 0) {
        int rc = fstat(obj, &st);
        close(obj);
        if (rc < 0) return -1;
        for (int i = 0; i < BRK; ++i)
            if (st.st_dev == objects[i].st_dev && st.st_ino == objects[i].st_ino)
                return i;
    }
    if (map->pr_mflags & MA_EXEC) return EXEC;
    return (map->pr_mflags & MA_WRITE) ? WRITE : OTHER;
}

static int sample(int fd, size_t size, unsigned long page, int seq)
{
    const prpageheader_t *h = (const void *)buffer;
    struct count counts[GROUPS] = {{0}};
    if (size < sizeof *h || !h->pr_nmap || !h->pr_npage) return 4;
    const unsigned char *p = (const void *)(h + 1);
    const unsigned char *end = (const unsigned char *)buffer + size;
    unsigned long left = h->pr_npage;
    for (unsigned long i = 0; i < h->pr_nmap; ++i) {
        if ((size_t)(end - p) < sizeof(prasmap_t)) return 5;
        const prasmap_t *map = (const void *)p;
        p += sizeof *map;
        unsigned long n = map->pr_npage;
        if (map->pr_pagesize != page || !n || n > left || n > (size_t)(end-p)) return 6;
        size_t span = (n + sizeof(long) - 1) & ~(sizeof(long) - 1);
        if (span > (size_t)(end-p)) return 7;
        int id = group(fd, map);
        if (id < 0) return 8;
        struct count *c = &counts[id];
        c->pages += n;
        left -= n;
        for (unsigned long j = 0; j < n; ++j) {
            if (p[j] & ~(PG_REFERENCED | PG_HWMAPPED | PG_MODIFIED)) return 9;
            c->mapped += !!(p[j] & PG_HWMAPPED);
            c->referenced += !!(p[j] & PG_REFERENCED);
            c->modified += !!(p[j] & PG_MODIFIED);
        }
        p += span;
    }
    if (left || p != end || !counts[CORE].pages) return 10;
    printf("window251 %d %ld %ld %lu", seq, (long)h->pr_tstamp.tv_sec,
           (long)h->pr_tstamp.tv_nsec, h->pr_npage);
    for (int i = 0; i < GROUPS; ++i) {
        const struct count *c = &counts[i];
        printf(" %lu %lu %lu %lu", c->pages,c->mapped,c->referenced,c->modified);
    }
    putchar('\n');
    return ferror(stdout) || fflush(stdout) ? 11 : 0;
}

int main(int argc, char **argv)
{
    char path[128], *end;
    long page = sysconf(_SC_PAGESIZE);
    if (argc != 2 || page <= 0 || page % 1024) return 1;
    long pid = strtol(argv[1], &end, 10);
    if (errno || *end || pid <= 0) return 1;
    for (int i = 0; i < BRK; ++i) {
        sprintf(path, "/mnt/libreoffice/program/%s", files[i]);
        if (stat(path, &objects[i])) { perror(path); return 2; }
    }
    sprintf(path, "/proc/%ld", pid);
    int fd = open(path, O_RDONLY);
    prpsinfo_t info;
    if (fd < 0 || ioctl(fd, PIOCPSINFO, &info) < 0 ||
        info.pr_pid != pid || strcmp(info.pr_fname,"soffice.bin")) return 2;
    int pd = ioctl(fd, PIOCOPENPD, 0);
    if (pd < 0) { perror("PIOCOPENPD"); return 3; }
    printf("pages251 %ld %ld\n", pid, page);
    int seq = 0;
    for (;;) {
        ssize_t n = read(pd, buffer, sizeof buffer);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) {
            if (seq < 2 || (n < 0 && errno != ENOENT && errno != ESRCH) ||
                ioctl(fd, PIOCPSINFO, &info) >= 0 || (errno != ENOENT && errno != ESRCH)) {
                perror("page data"); return 12;
            }
            printf("stopped251 %ld %d\n", pid, seq);
            return fclose(stdout) != 0;
        }
        int rc = sample(fd, n, page, seq++);
        if (rc) { fprintf(stderr,"page data rejected %d\n",rc); return rc; }
        sleep(5);
    }
}
