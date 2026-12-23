/* Single-CPU host-side SS2 allocation lifetime diagnostic. Private test
 * guest only. Match the instrumented store, read one fixed record, never
 * dereference the returned pointer. Emit counts and PCs without addresses
 * of any heap blocks. */
#include <qemu-plugin.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

struct allocation { guint32 born, size, pc[10]; };
static FILE *out;
static volatile unsigned char *phase;
static GHashTable *blocks;
static GByteArray *buf;
static unsigned strings, current, ready, tests, starts, failures, unknown, replaced;
static guint64 live, high, calls, churn;

static gint address_order(gconstpointer left, gconstpointer right)
{
    guint a = GPOINTER_TO_UINT(left), b = GPOINTER_TO_UINT(right);
    return (a > b) - (a < b);
}

static void snapshot(void)
{
    fprintf(out, "phase %u %u %llu %u %llu %llu %llu %u %u dense8192\n", starts, current,
            (unsigned long long)live, g_hash_table_size(blocks), (unsigned long long)high,
            (unsigned long long)calls, (unsigned long long)churn, unknown, replaced);
    /* Sort only on the host. Drop every unoccupied 8 KiB region,
     * retaining offsets for both 4 KiB and 8 KiB accounting. The
     * resulting coordinates are local to this single snapshot. */
    GList *keys = g_list_sort(g_hash_table_get_keys(blocks), address_order);
    guint64 limit = 0, skipped = 0;
    for (GList *item = keys; item; item = item->next) {
        struct allocation *a = g_hash_table_lookup(blocks, item->data);
        guint64 base = GPOINTER_TO_UINT(item->data);
        guint64 page = base / 8192;
        guint64 end = base + (a->size ? a->size : 1);
        if (end > (G_GUINT64_CONSTANT(1) << 32)) ++failures;
        if (page > limit) skipped += page - limit;
        limit = MAX(limit, (end + 8191) / 8192);
        fprintf(out, "%u %u @%x", a->born, a->size, (guint32)(base - skipped * 8192));
        for (unsigned i = 0; i < 10 && a->pc[i]; ++i)
            fprintf(out, " %x", a->pc[i]);
        fputc('\n', out);
    }
    g_list_free(keys);
    fflush(out);
}

static void consume(guint32 *req, unsigned n)
{
    unsigned op = req[1], size = req[4];
    gpointer old = GUINT_TO_POINTER(req[2]), key = GUINT_TO_POINTER(req[3]);
    if (!n || n > 31 || req[0] != 0x53535400 || op < 1 || op > 8) {
        if (++failures < 5) fprintf(out, "bad %u %x %u\n", n, req[0], op);
        return;
    }
    if (op == 4) {
        if (starts && !ready) ++failures;
        if (size > 1 || (starts && strings != size)) ++failures;
        strings = size;
        ++starts;
        ready = tests = unknown = replaced = 0;
        live = high = calls = churn = 0;
        g_hash_table_remove_all(blocks);
        current = n;
        return;
    }
    if (!starts || n < current) { ++failures; return; }
    /* Never mix backing malloc requests with their logical occupants.
     * Both modes run the original allocator self-test before readiness. */
    if ((op >= 7 && (!strings || !ready)) ||
        (strings && ready && op <= 3) ||
        (op == 7 && (old || !key || !size)) ||
        (op == 8 && (!old || key || size))) {
        ++failures;
        return;
    }
    while (n > current) {
        snapshot();
        ++current;
        high = live;
        calls = churn = 0;
    }
    struct allocation *prev = g_hash_table_lookup(blocks, old);
    if (op == 5) {
        if (ready || !prev || prev->size != size || size != (tests ? 8123 : 3973))
            ++failures;
        ++tests;
        return;
    }
    if (op == 6) {
        if (ready || tests != 2 || live || g_hash_table_size(blocks)) ++failures;
        ready = 1;
        high = calls = churn = 0;
        fprintf(out, "begin %u %u %u%s\n", starts, current, failures,
                strings ? " strings" : "");
        fflush(out);
        return;
    }
    if (old) {
        if (prev) {
            live -= prev->size;
            g_hash_table_remove(blocks, old);
        } else ++unknown;
    }
    if (key) {
        struct allocation *a = g_hash_table_lookup(blocks, key);
        if (a) { live -= a->size; ++replaced; }
        else {
            a = g_new(struct allocation, 1);
            g_hash_table_insert(blocks, key, a);
        }
        a->born = current;
        a->size = size;
        memcpy(a->pc, req + 5, sizeof(a->pc));
        live += size;
        high = MAX(high, live);
        ++calls;
        churn += size;
    }
}

static void event(unsigned cpu, qemu_plugin_meminfo_t info, uint64_t addr, void *data)
{
    (void)cpu; (void)data;
    guint32 req[15];
    if (qemu_plugin_mem_size_shift(info) != 2 ||
        !qemu_plugin_read_memory_vaddr(addr, buf, sizeof(req))) {
        ++failures;
        return;
    }
    memcpy(req, buf->data, sizeof(req));
    for (unsigned i = 0; i < 15; ++i) req[i] = GUINT32_FROM_BE(req[i]);
    consume(req, *phase);
}

static void translate(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    (void)id;
    static const unsigned char signature[12] = {
        0x03,0x14,0xd4,0xd5, 0x82,0x10,0x60,0x00, 0xc2,0x22,0x00,0x00 };
    if (qemu_plugin_tb_n_insns(tb) < 3) return;
    for (unsigned i = 0; i < 3; ++i) {
        unsigned char b[4];
        struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
        if (qemu_plugin_insn_data(insn, b, 4) != 4 ||
            memcmp(signature + i*4, b, 4)) return;
        if (i == 2) qemu_plugin_register_vcpu_mem_cb(insn, event,
            QEMU_PLUGIN_CB_R_REGS, QEMU_PLUGIN_MEM_W, NULL);
    }
}

static void finish(qemu_plugin_id_t id, void *arg)
{
    (void)id; (void)arg;
    if (starts) snapshot();
    fprintf(out, "end %u %u %u\n", starts, ready, failures);
    fclose(out);
    g_byte_array_unref(buf);
    g_hash_table_destroy(blocks);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id,
    const qemu_info_t *info, int argc, char **argv)
{
    if (argc != 2 || strncmp(argv[0], "out=", 4) || strncmp(argv[1], "phase=", 6)
        || strcmp(info->target_name, "sparc") || !info->system_emulation
        || info->system.smp_vcpus != 1) return -1;
    out = fopen(argv[0]+4, "wx");
    if (!out) return -1;
    int fd = open(argv[1]+6, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd < 0 || ftruncate(fd, 1)) return -1;
    phase = mmap(NULL, 1, PROT_READ, MAP_SHARED, fd, 0);
    close(fd);
    if (phase == MAP_FAILED) return -1;
    buf = g_byte_array_sized_new(60);
    blocks = g_hash_table_new_full(g_direct_hash, g_direct_equal, NULL, g_free);
    qemu_plugin_register_vcpu_tb_trans_cb(id, translate);
    qemu_plugin_register_atexit_cb(id, finish, NULL);
    return 0;
}
