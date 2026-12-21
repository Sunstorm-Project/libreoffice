/* Single-CPU SS2 diagnostic. Collect first word reads per interval from
 * code matching installed SPARC text. No data values or physical addresses. */
#include <qemu-plugin.h>
#include <arpa/inet.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
enum { readers = 11, regions = 4, interval = 32768, limit = 1U << 24 };
static struct image {
    unsigned mask, pc, off, size;
    const unsigned char *text;
    uint32_t seen;
} images[readers];
static struct range { unsigned start, end; } ranges[regions];
static volatile const unsigned char *phase;
static FILE *out;
static uint32_t last[limit], epoch, previous, count, errors, words;

static void emit(uint32_t word)
{
    if (words >= (1U << 25))
        return;
    ++words;
    word = htonl(word);
    if (fwrite(&word, sizeof(word), 1, out) != 1 || words == (1U << 25))
        ++errors;
}

static void load(unsigned cpu, qemu_plugin_meminfo_t info, uint64_t addr, void *opaque)
{
    (void)cpu;
    struct image *im = opaque;
    unsigned n = *phase;
    if (!n || n >= 32 || !(im->mask & (1U << n)))
        return;
    unsigned k = 0;
    while (k < regions && (addr < ranges[k].start || addr >= ranges[k].end))
        ++k;
    if (k == regions)
        return;
    unsigned shift = qemu_plugin_mem_size_shift(info);
    if (shift > 4) {
        ++errors;
        return;
    }
    if (previous != n || count == interval) {
        previous = n;
        count = 0;
        ++epoch;
        emit(0x80000000u | n);
    }
    ++count;
    im->seen |= 1U << n;
    uint64_t stop = addr + (1U << shift);
    if (stop > ranges[k].end)
        stop = ranges[k].end;
    for (unsigned id = addr >> 2; id <= (stop-1) >> 2; ++id) {
        if (last[id] != epoch) {
            last[id] = epoch;
            emit((uint32_t)(im-images) << 24 | id);
        }
    }
}

static void translate(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    (void)id;
    uint64_t pc = qemu_plugin_tb_vaddr(tb);
    size_t n = qemu_plugin_tb_n_insns(tb);
    if (pc > UINT32_MAX || (pc & 3) || n < 2)
        return;
    for (unsigned j = 0; j < readers; ++j) {
        struct image *im = &images[j];
        if (pc < im->pc || pc-im->pc >= im->size || n > (im->size-(pc-im->pc))/4)
            continue;
        size_t i;
        for (i = 0; i < n; ++i) {
            struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
            unsigned char bytes[4];
            if (qemu_plugin_insn_vaddr(insn) != pc+4*i ||
                qemu_plugin_insn_data(insn, bytes, 4) != 4 ||
                memcmp(bytes, im->text+(pc-im->pc)+4*i, 4))
                break;
        }
        if (i != n)
            continue;
        for (i = 0; i < n; ++i)
            qemu_plugin_register_vcpu_mem_cb(qemu_plugin_tb_get_insn(tb,i),load,
                QEMU_PLUGIN_CB_NO_REGS,QEMU_PLUGIN_MEM_R,im);
        return;
    }
}

static void finish(qemu_plugin_id_t id, void *opaque)
{
    (void)id;
    (void)opaque;
    emit(0xffffffffu);
    for (unsigned i = 0; i < readers; ++i)
        emit(images[i].seen);
    emit(errors);
    emit(0xfffffffeu);
    fclose(out);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id,
    const qemu_info_t *info, int argc, char **argv)
{
    if (argc != 3 || strncmp(argv[0],"out=",4) || strncmp(argv[1],"phase=",6) ||
        strncmp(argv[2],"images=",7) || strcmp(info->target_name,"sparc") ||
        !info->system_emulation || info->system.smp_vcpus != 1)
        return -1;
    FILE *input = fopen(argv[2]+7,"r");
    if (!input)
        return -1;
    uint32_t signature[8];
    for (unsigned i = 0; i < 8; ++i)
        if (fscanf(input,"%8x",&signature[i]) != 1)
            return -1;
    for (unsigned i = 0; i < regions; ++i) {
        struct range *r = &ranges[i];
        if (fscanf(input,"%x %x",&r->start,&r->end) != 2 || r->start >= r->end ||
            r->end > 4*limit || (i && r->start < ranges[i-1].end))
            return -1;
    }
    for (unsigned i = 0; i < readers; ++i) {
        char path[1024];
        struct image *im = &images[i];
        if (fscanf(input,"%x %x %x %x %1023s", &im->mask, &im->pc,
                   &im->off, &im->size, path) != 5 || !im->size)
            return -1;
        int fd = open(path, O_RDONLY);
        struct stat st;
        if (fd < 0 || fstat(fd,&st) || (uint64_t)im->off+im->size > (uint64_t)st.st_size)
            return -1;
        const unsigned char *p = mmap(NULL, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
        close(fd);
        if (p == MAP_FAILED)
            return -1;
        im->text = p+im->off;
    }
    char extra;
    if (fscanf(input," %c",&extra) != EOF)
        return -1;
    fclose(input);
    out = fopen(argv[0]+4,"wbx");
    int fd = open(argv[1]+6,O_RDWR|O_CREAT|O_EXCL,0600);
    if (!out || fd < 0 || ftruncate(fd,1))
        return -1;
    phase = mmap(NULL,1,PROT_READ,MAP_SHARED,fd,0);
    close(fd);
    if (phase == MAP_FAILED)
        return -1;
    emit(0x53535452u);
    for (unsigned i = 0; i < 8; ++i)
        emit(signature[i]);
    qemu_plugin_register_vcpu_tb_trans_cb(id,translate);
    qemu_plugin_register_atexit_cb(id,finish,NULL);
    return 0;
}
