/* Host-side SS2 QEMU plugin. Record executed translation block entries
 * and fingerprints, never guest data or a guest instruction dump.
 * Diagnostic only. No timing comparisons with uninstrumented runs. */
#include <qemu-plugin.h>
#include <stdint.h>
#include <stdlib.h>
#include <arpa/inet.h>
#include <sys/mman.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

struct slot {
    uint64_t prefix, hash;
    uint32_t pc, count;
    unsigned length, phases;
};
#define NSLOTS (1U << 21)
static struct slot slots[NSLOTS];
static FILE *out;
static volatile unsigned char *phase;
static unsigned dropped;

/* Optional order trace. Keep the first entry of each translated block
 * per interval of 32768 block entries in the specified virtual range.
 * Ids refer to the fingerprint table, never to guest data. The offline
 * reader must still validate each block against the linked text. */
static FILE *windows;
static unsigned low, high, last[NSLOTS], epoch, marker, entries, words;

static void record(unsigned value)
{
    if (words >= (1U << 25))
        return;
    ++words;
    uint32_t v = htonl(value);
    if (fwrite(&v, sizeof(v), 1, windows) != 1 || words == (1U << 25))
        ++dropped;
}

static void window_hit(struct slot *s, unsigned current)
{
    if (marker != current || entries == 32768) {
        marker = current;
        ++epoch;
        entries = 0;
        record(0x80000000u | current);
    }
    ++entries;
    unsigned id = (unsigned)(s-slots);
    if (last[id] != epoch) {
        last[id] = epoch;
        record(id);
    }
}

static void hit(unsigned cpu, void *opaque)
{
    (void)cpu;
    struct slot *s = opaque;
    unsigned current = *phase;
#ifdef SST251_ACTIVE_PHASE_ONLY
    /* A dedicated single-operation run. Count only entries between the
       host's begin/end markers, excluding boot, load and verification. */
    if (!current || current >= 32)
        return;
#endif
    if (current < 32)
        s->phases |= 1U << current;
    if (windows && current && current < 32 && s->pc >= low && s->pc < high)
        window_hit(s, current);
    if (s->count != UINT32_MAX)
        ++s->count;
}

/* Single-vCPU system only. Multiple translations can have the same key.
 * Count entry to a block, not completion of each instruction in it. */
static void translate(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    (void)id;
    uint64_t pc = qemu_plugin_tb_vaddr(tb);
    if (pc > UINT32_MAX || (pc & 3))
        return;
    uint64_t h = UINT64_C(14695981039346656037), prefix = 0;
    size_t n = qemu_plugin_tb_n_insns(tb);
    unsigned length = 0;
    for (size_t i = 0; i < n; ++i) {
        struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
        unsigned char bytes[4];
        if (qemu_plugin_insn_vaddr(insn) != pc + length ||
            qemu_plugin_insn_data(insn, bytes, 4) != 4)
            break;
        for (unsigned j = 0; j < 4; ++j)
            h = (h ^ bytes[j]) * UINT64_C(1099511628211);
        length += 4;
        if (length == 16)
            prefix = h;
    }
    if (!length)
        return;
    unsigned key = (unsigned)(h ^ (h >> 32)) + (unsigned)(pc >> 2) * 2654435761U;
    for (unsigned probe = 0; probe < 128; ++probe) {
        struct slot *s = &slots[(key + probe) & (NSLOTS - 1)];
        if (!s->length) {
            s->pc = pc;
            s->length = length;
            s->prefix = prefix;
            s->hash = h;
        }
        if (s->pc == pc && s->length == length && s->hash == h) {
            qemu_plugin_register_vcpu_tb_exec_cb(tb, hit, QEMU_PLUGIN_CB_NO_REGS, s);
            return;
        }
    }
    ++dropped;
}

static void finish(qemu_plugin_id_t id, void *opaque)
{
    (void)id;
    (void)opaque;
    size_t rows = 0;
    if (windows)
        record(0xffffffffu);
    for (unsigned i = 0; i < NSLOTS; ++i) {
        struct slot *s = &slots[i];
        if (!s->count)
            continue;
        fprintf(out, "%x %u %llx %llx %u %x\n", s->pc, s->length,
                (unsigned long long)s->prefix, (unsigned long long)s->hash, s->count, s->phases);
        if (windows)
            record(i);
        ++rows;
    }
    if (windows) {
        record(0xfffffffeu);
        if (fclose(windows))
            ++dropped;
    }
    fprintf(out, "end %zu %u\n", rows, dropped);
    fclose(out);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id,
    const qemu_info_t *info, int argc, char **argv)
{
    if ((argc != 2 && argc != 5) || strncmp(argv[0], "out=", 4) || strncmp(argv[1], "phase=", 6) ||
        strcmp(info->target_name, "sparc") ||
        !info->system_emulation || info->system.smp_vcpus != 1)
        return -1;
    if (argc == 5) {
        char tail;
        if (strncmp(argv[2], "windows=", 8) ||
            sscanf(argv[3], "low=%x%c", &low, &tail) != 1 ||
            sscanf(argv[4], "high=%x%c", &high, &tail) != 1 ||
            !low || low >= high || (low | high) % 4)
            return -1;
        windows = fopen(argv[2]+8, "wbx");
        if (!windows)
            return -1;
        record(0x53535457u);
        record(low);
        record(high);
    }
    out = fopen(argv[0]+4, "wx");
    if (!out)
        return -1;
    int fd = open(argv[1]+6, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd < 0 || ftruncate(fd, 1))
        return -1;
    phase = mmap(NULL, 1, PROT_READ, MAP_SHARED, fd, 0);
    close(fd);
    if (phase == MAP_FAILED)
        return -1;
    qemu_plugin_register_vcpu_tb_trans_cb(id, translate);
    qemu_plugin_register_atexit_cb(id, finish, NULL);
    return 0;
}
