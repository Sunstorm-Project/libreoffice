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
    g_hash_table_destroy(blocks);
    fclose(out);
    puts("heap events checked lifetime, resize, address reuse, phase gaps, reset and failures");
    return 0;
}
