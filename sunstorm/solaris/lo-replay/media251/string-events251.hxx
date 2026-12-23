// SPDX-License-Identifier: MPL-2.0
// Instrument the logical request, including strings larger than the pool.
// Report before release so another thread cannot reuse the slot first.
extern "C" void sst_string_event251(void*, std::size_t, int);
namespace sst_strings {
static void* tracked_allocate(std::size_t n) {
    void* p = allocate(n);
    if (p)
        sst_string_event251(p, n, 1);
    return p;
}
static void tracked_release(void* p) {
    if (p)
        sst_string_event251(p, 0, 0);
    release(p);
}
}
