/* Host-only deterministic replay of allocation bookkeeping and failure paths. */
#include <assert.h>
#include "heap-events251.c"

static void send_event(unsigned op, unsigned old, unsigned ptr, unsigned size, unsigned tag)
{
    guint32 msg[15] = {0x53535400, op, old, ptr, size, 0x10020};
    consume(msg, tag);
}

int main(void)
{
    out = tmpfile();
    assert(out);
    blocks = g_hash_table_new_full(g_direct_hash, g_direct_equal, NULL, g_free);
    send_event(4, 0, 0, 0, 1);
    send_event(1, 0, 8, 3973, 1);
    send_event(5, 8, 0, 3973, 1);
    send_event(3, 8, 16, 8123, 1);
    send_event(5, 16, 0, 8123, 1);
    send_event(2, 16, 0, 0, 1);
    send_event(6, 0, 0, 0, 1);
    assert(!failures && ready && !live && !high && !calls);
    send_event(1, 0, 8, 32, 1);
    send_event(1, 0, 16, 256, 1);
    send_event(2, 16, 0, 0, 1);
    assert(high == 288 && live == 32 && calls == 2 && churn == 288);
    send_event(3, 8, 8, 128, 3);
    assert(current == 3 && live == 128 && high == 128 && !failures);
    send_event(1, 0, 8, 72, 3);
    send_event(2, 16, 0, 0, 3);
    assert(replaced == 1 && unknown == 1 && live == 72);
    send_event(3, 8, 0, 0, 4);
    assert(!live && !failures && g_hash_table_size(blocks) == 0);
    send_event(4, 0, 0, 0, 9);
    assert(!unknown && !replaced && !ready && starts == 2);
    send_event(6, 0, 0, 0, 9);
    send_event(1, 0, 16, 32, 8);
    assert(failures == 2);
    // Page positions are local to one marker. Exercise unsigned ordering,
    // holes, overlap, crossing 8 KiB and the last byte of the address space.
    g_hash_table_remove_all(blocks);
    long offset = ftell(out);
    assert(offset >= 0);
    send_event(1, 0, 0xffffff00, 256, 9);
    send_event(1, 0, 0x101ff0, 32, 9);
    send_event(1, 0, 0x102008, 8, 9);
    send_event(1, 0, 0x202000, 0, 9);
    snapshot();
    assert(fseek(out, offset, SEEK_SET) == 0);
    char line[160];
    assert(fgets(line, sizeof(line), out));
    assert(!strcmp(line, "phase 2 9 296 4 296 4 296 0 0 dense8192\n"));
    const char *expected[] = {"9 32 @1ff0 10020\n", "9 8 @2008 10020\n",
                              "9 0 @4000 10020\n", "9 256 @7f00 10020\n"};
    for (unsigned i = 0; i < G_N_ELEMENTS(expected); ++i) {
        assert(fgets(line, sizeof(line), out));
        assert(!strcmp(line, expected[i]));
    }
    assert(!fgets(line, sizeof(line), out));
    assert(fseek(out, 0, SEEK_END) == 0);
    send_event(1, 0, 0xfffffff8, 9, 9);
    snapshot();
    assert(failures == 3);
    send_event(7, 0, 8, 20, 9);
    assert(failures == 4);
    failures = starts = ready = 0;
    send_event(4, 0, 0, 1, 1);
    send_event(1, 0, 8, 3973, 1);
    send_event(5, 8, 0, 3973, 1);
    send_event(3, 8, 16, 8123, 1);
    send_event(5, 16, 0, 8123, 1);
    send_event(2, 16, 0, 0, 1);
    send_event(6, 0, 0, 0, 1);
    send_event(7, 0, 8, 20, 1);
    send_event(7, 0, 32, 265, 1);
    send_event(8, 8, 0, 0, 2);
    send_event(7, 0, 8, 16, 2);
    assert(strings && ready && !failures && !unknown && !replaced);
    assert(live == 281 && high == 285 && churn == 16 && calls == 1);
    send_event(1, 0, 64, 2032, 2);
    send_event(7, 0, 64, 0, 2);
    send_event(8, 0, 64, 16, 2);
    assert(failures == 3 && live == 281);
    send_event(4, 0, 0, 0, 9);
    assert(failures == 4);
    g_hash_table_destroy(blocks);
    fclose(out);
    puts("heap events checked lifetime, resize, address reuse, phase gaps, reset and failures");
    return 0;
}
