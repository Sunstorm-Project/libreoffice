/* Host-only SS2 data working set diagnostic. No guest data values collected.
 * A descriptor is a phase mask, guest text address, file offset, size and
 * matching installed ELF path. Restrict callbacks to matching SPARC blocks. */
#include <qemu-plugin.h>
#include <stdint.h>
#include <stdio.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
struct image {
    unsigned mask, address, offset, size;
    const unsigned char *text;
    unsigned seen;
};
static struct image images[4];
static struct page { uint32_t read, write; } pages[1U << 20];
/* Optional frame tracking only compares accesses within one launch.
 * No physical addresses or memory contents are written to the report. */
struct frame {
    uint32_t last, changed, within, compared;
    unsigned phase;
};
static struct frame *frames;
static volatile const unsigned char *phase;
static FILE *out;
static unsigned invalid;

static void access_page(unsigned cpu, qemu_plugin_meminfo_t info,
                        uint64_t addr, void *opaque)
{
    (void)cpu;
    struct image *image = opaque;
    unsigned n = *phase;
    if (!n || n >= 32 || !(image->mask & (1U << n)))
        return;
    unsigned shift = qemu_plugin_mem_size_shift(info);
    if (shift > 12 || addr > UINT32_MAX - ((1U << shift) - 1)) {
        ++invalid;
        return;
    }
    unsigned bit = 1U << n;
    image->seen |= bit;
    unsigned stop = (addr + (1U << shift) - 1) >> 12;
    if (frames) {
        struct qemu_plugin_hwaddr *h = qemu_plugin_get_hwaddr(info, addr);
        if (!h || qemu_plugin_hwaddr_is_io(h) || (addr >> 12) != stop) {
            ++invalid;
            return;
        }
        uint64_t physical = qemu_plugin_hwaddr_phys_addr(h);
        if ((physical & 4095) != (addr & 4095) || (physical >> 12) > UINT32_MAX) {
            ++invalid;
            return;
        }
        uint32_t now = physical >> 12;
        struct frame *f = &frames[stop];
        /* Start markers in the standard 31-phase SS2 driver. */
        unsigned start = n >= 30 ? 30 : n >= 23 ? 23 : n >= 20 ? 20 :
                         n >= 11 ? 11 : n >= 9 ? 9 : 1;
        if (f->phase >= start && f->phase < n) {
            f->compared |= bit;
            if (now != f->last)
                f->changed |= bit;
        } else if (f->phase == n && now != f->last) {
            f->within |= bit;
        }
        f->last = now;
        f->phase = n;
    }
    int write = qemu_plugin_mem_is_store(info);
    for (unsigned i = addr >> 12; i <= stop; ++i) {
        if (write)
            pages[i].write |= bit;
        else
            pages[i].read |= bit;
    }
}

static void translate(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    (void)id;
    uint64_t pc = qemu_plugin_tb_vaddr(tb);
    size_t count = qemu_plugin_tb_n_insns(tb);
    if (pc > UINT32_MAX || (pc & 3) || count < 2)
        return;
    for (unsigned k = 0; k < 4; ++k) {
        struct image *im = &images[k];
        if (pc < im->address || pc >= (uint64_t)im->address + im->size)
            continue;
        size_t pos = pc - im->address;
        if (count > (im->size - pos) / 4)
            continue;
        size_t i;
        for (i = 0; i < count; ++i) {
            unsigned char bytes[4];
            struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
            if (qemu_plugin_insn_vaddr(insn) != pc + 4*i ||
                qemu_plugin_insn_data(insn, bytes, 4) != 4 ||
                memcmp(bytes, im->text + pos + 4*i, 4))
                break;
        }
        if (i != count)
            continue;
        for (i = 0; i < count; ++i)
            qemu_plugin_register_vcpu_mem_cb(qemu_plugin_tb_get_insn(tb,i),
                access_page, QEMU_PLUGIN_CB_NO_REGS, QEMU_PLUGIN_MEM_RW, im);
    }
}

static void finish(qemu_plugin_id_t id, void *opaque)
{
    (void)id;
    (void)opaque;
    for (unsigned i = 0; i < 4; ++i)
        fprintf(out, "image %x %x\n", images[i].address, images[i].seen);
    unsigned rows = 0;
    for (unsigned i = 0; i < (1U << 20); ++i)
        if (pages[i].read || pages[i].write) {
            fprintf(out, "%x %x %x", i, pages[i].read, pages[i].write);
            if (frames)
                fprintf(out, " %x %x %x", frames[i].compared, frames[i].changed, frames[i].within);
            fputc('\n', out);
            ++rows;
        }
    fprintf(out, "end %u %u\n", rows, invalid);
    fclose(out);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id,
    const qemu_info_t *info, int argc, char **argv)
{
    if (argc == 4 && !strcmp(argv[3], "frames=on")) {
        frames = mmap(NULL, (1U << 20) * sizeof(*frames), PROT_READ|PROT_WRITE,
                      MAP_PRIVATE|MAP_ANON, -1, 0);
        if (frames == MAP_FAILED)
            return -1;
        --argc;
    }
    if (argc != 3 || strncmp(argv[0],"out=",4) || strncmp(argv[1],"phase=",6) ||
        strncmp(argv[2],"images=",7) || strcmp(info->target_name,"sparc") ||
        !info->system_emulation || info->system.smp_vcpus != 1)
        return -1;
    FILE *input = fopen(argv[2]+7, "r");
    if (!input)
        return -1;
    for (unsigned i = 0; i < 4; ++i) {
        char path[1024];
        struct image *im = &images[i];
        if (fscanf(input,"%x %x %x %x %1023s", &im->mask, &im->address,
                   &im->offset, &im->size, path) != 5 || !im->size)
            return -1;
        int fd = open(path, O_RDONLY);
        struct stat st;
        if (fd < 0 || fstat(fd, &st) || (uint64_t)im->offset + im->size > (uint64_t)st.st_size)
            return -1;
        const unsigned char *p = mmap(NULL, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
        close(fd);
        if (p == MAP_FAILED)
            return -1;
        im->text = p + im->offset;
    }
    fclose(input);
    out = fopen(argv[0]+4,"wx");
    int fd = open(argv[1]+6,O_RDWR|O_CREAT|O_EXCL,0600);
    if (!out || fd < 0 || ftruncate(fd,1))
        return -1;
    phase = mmap(NULL,1,PROT_READ,MAP_SHARED,fd,0);
    close(fd);
    if (phase == MAP_FAILED)
        return -1;
    qemu_plugin_register_vcpu_tb_trans_cb(id,translate);
    qemu_plugin_register_atexit_cb(id,finish,NULL);
    return 0;
}
