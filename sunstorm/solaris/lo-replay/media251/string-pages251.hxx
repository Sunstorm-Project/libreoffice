// Small RTL string storage for the private Solaris SAL build.
// Use libc for the backing chunks and for requests over 128 bytes.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <new>
#include <pthread.h>
#ifdef SST251_STRING_STATS
#include <cstdio>
#endif

namespace sst_strings {
#ifdef SST251_STRING_BANDS
// Reserve room for the Solaris malloc header. A partially filled size
// class now strands at most half as much space in its final chunk.
constexpr std::size_t chunk = 2032;
constexpr unsigned bandShift = 9;
#else
constexpr std::size_t chunk = 4080;
#endif
constexpr unsigned limit = 128;
constexpr unsigned initial = 256;
#ifdef SST251_COMPACT_STRINGS
constexpr unsigned alignment = 4;
#else
constexpr unsigned alignment = 8;
#endif
// Only RTL byte and UTF-16 strings use this pool. A free slot must also
// hold a pointer, copied with memcpy even on a 64-bit test host.
constexpr unsigned slotFor(unsigned size) {
    return size <= 64 ? (size-1)/alignment : 64/alignment + (size-65)/8;
}
constexpr unsigned strideFor(unsigned slot) {
    return slot < 64/alignment ? (slot+1)*alignment : 72+(slot-64/alignment)*8;
}
struct alignas(8) Page {
    Page* next;
    Page** prev;
    void* recycled;
    unsigned short used, cursor, stride;
};

#ifdef SST251_STRING_BANDS
constexpr unsigned bands = 4;
static_assert(chunk <= (bands << bandShift));
#else
constexpr unsigned bands = 2;
#endif

struct Pool {
    pthread_mutex_t lock;
    Page* available[slotFor(limit)+1][bands];
    Page* local[initial];
    Page** table;
    std::size_t count, capacity;
};

static Pool pool = { PTHREAD_MUTEX_INITIALIZER, {}, {}, pool.local, 0, initial };

#ifdef SST251_STRING_STATS
// Updated under the existing allocator lock. Excludes libc allocations.
struct Usage {
    std::size_t live, peak, chunks, peakChunks, rounded, peakRounded;
    unsigned long allocations;
};
static Usage usage{};
static void emitUsage(const Usage& snapshot) {
    std::fprintf(stderr, "strings251 step=%u allocations=%lu peakSlots=%lu chunksAtPeak=%lu peakChunks=%lu chunkBytes=%lu peakRounded=%lu\n",
        alignment, snapshot.allocations, static_cast<unsigned long>(snapshot.peak),
        static_cast<unsigned long>(snapshot.chunks), static_cast<unsigned long>(snapshot.peakChunks),
        static_cast<unsigned long>(chunk), static_cast<unsigned long>(snapshot.peakRounded));
}
__attribute__((destructor)) static void reportUsage() {
    pthread_mutex_lock(&pool.lock);
    const auto snapshot = usage;
    pthread_mutex_unlock(&pool.lock);
    emitUsage(snapshot);
}
#endif

// Keep owner lookups in a dense pointer array. Walking intrusive hash chains
// can fault in unrelated chunks even for a string allocated by libc.
static std::size_t upper(const void* p) {
    std::size_t lo = 0, hi = pool.count;
    while (lo < hi) {
        const auto mid = lo + (hi-lo)/2;
        if (reinterpret_cast<std::uintptr_t>(pool.table[mid]) <=
            reinterpret_cast<std::uintptr_t>(p))
            lo = mid + 1;
        else
            hi = mid;
    }
    return lo;
}

static bool insert(Page* page) {
    if (pool.count == pool.capacity) {
        // Each indexed chunk occupies at least 2032 bytes, so twice the pointer
        // storage fits in size_t even on a 32-bit target.
        auto table = static_cast<Page**>(std::malloc(2*pool.capacity*sizeof(Page*)));
        if (!table)
            return false;
        std::memcpy(table, pool.table, pool.count*sizeof(Page*));
        if (pool.table != pool.local)
            std::free(pool.table);
        pool.table = table;
        pool.capacity *= 2;
    }
    auto pos = upper(page);
    std::memmove(pool.table+pos+1, pool.table+pos, (pool.count-pos)*sizeof(Page*));
    pool.table[pos] = page;
    ++pool.count;
    return true;
}

static void erase(std::size_t pos) {
    --pool.count;
    std::memmove(pool.table+pos, pool.table+pos+1, (pool.count-pos)*sizeof(Page*));
    if (pool.count <= initial/2 && pool.table != pool.local) {
        std::memcpy(pool.local, pool.table, pool.count*sizeof(Page*));
        std::free(pool.table);
        pool.table = pool.local;
        pool.capacity = initial;
    }
}

#ifdef SST251_STRING_BANDS
// Count occupied bytes so the V7 release path needs no multiply or divide.
// Even a full chunk fits in the last band.
static unsigned band(Page* page) { return page->used >> bandShift; }
#else
static bool band(Page* page) {
    return std::size_t(page->used) * page->stride >= (chunk-sizeof(Page))*3/4;
}
#endif

static void attach(Page* page) {
#if defined(SST251_COMPACT_STRINGS) || defined(SST251_STRING_STATS)
    Page** head = &pool.available[slotFor(page->stride)][band(page)];
#else
    Page** head = &pool.available[page->stride/8 - 1][band(page)];
#endif
    page->next = *head;
    page->prev = head;
    if (*head)
        (*head)->prev = &page->next;
    *head = page;
}

static void detach(Page* page) {
    *page->prev = page->next;
    if (page->next)
        page->next->prev = page->prev;
    page->prev = nullptr;
}

static void* allocate(std::size_t size) {
    if (!size || size > limit)
        return std::malloc(size);
#if defined(SST251_COMPACT_STRINGS) || defined(SST251_STRING_STATS)
    unsigned slot = slotFor(size < sizeof(void*) ? sizeof(void*) : size);
#else
    unsigned slot = (size - 1) / 8;
#endif
    pthread_mutex_lock(&pool.lock);
    // Fill mostly occupied chunks first so sparse ones can drain.
#ifdef SST251_STRING_BANDS
    Page* page = nullptr;
    for (unsigned i = bands; i && !page; --i)
        page = pool.available[slot][i-1];
    // Before buying a chunk, try just the next class (at most 8 extra
    // bytes). The owning page supplies the stride on both paths.
    if (!page && slot < slotFor(limit))
        for (unsigned i = bands; i && !page; --i)
            page = pool.available[slot+1][i-1];
#else
    Page* page = pool.available[slot][1];
    if (!page)
        page = pool.available[slot][0];
#endif
    if (!page) {
        void* memory = std::malloc(chunk);
        if (!memory) {
            pthread_mutex_unlock(&pool.lock);
            return nullptr;
        }
        page = new (memory) Page{};
#if defined(SST251_COMPACT_STRINGS) || defined(SST251_STRING_STATS)
        page->stride = strideFor(slot);
#else
        page->stride = (slot + 1) * 8;
#endif
        page->cursor = sizeof(Page);
        if (!insert(page)) {
            pthread_mutex_unlock(&pool.lock);
            std::free(memory);
            return nullptr;
        }
        attach(page);
    }
    void* result = page->recycled;
    if (result)
        std::memcpy(&page->recycled, result, sizeof(void*));
    else {
        result = reinterpret_cast<unsigned char*>(page) + page->cursor;
        page->cursor += page->stride;
    }
    const auto priorBand = band(page);
#ifdef SST251_STRING_BANDS
    page->used += page->stride;
#else
    ++page->used;
#endif
#ifdef SST251_STRING_STATS
    ++usage.allocations;
    usage.live += page->stride;
    usage.rounded += (page->stride+7u) & ~7u;
    if (usage.rounded > usage.peakRounded)
        usage.peakRounded = usage.rounded;
    if (usage.live > usage.peak) {
        usage.peak = usage.live;
        usage.chunks = pool.count;
    }
    const bool growth = pool.count > usage.peakChunks;
    if (growth)
        usage.peakChunks = pool.count;
    const bool sample = (growth && (pool.count-1)%8 == 0) || usage.allocations%32768 == 0;
    Usage snapshot;
    if (sample)
        snapshot = usage;
#endif
    if (!page->recycled && page->cursor + page->stride > chunk)
        detach(page);
    else if (priorBand != band(page)) {
        detach(page);
        attach(page);
    }
    pthread_mutex_unlock(&pool.lock);
#ifdef SST251_STRING_STATS
    // Never perform I/O while holding the pool lock. Keep high-water
    // samples even if the process bypasses shared library finalizers.
    if (sample)
        emitUsage(snapshot);
#endif
    return result;
}

// The directory shifts on insertion and release. Remember indices only,
// never pointers into freed memory. A stale hint can only cause a miss:
// check the current directory bounds and the live chunk's address range.
static std::size_t owner(const void* p) {
    auto addr = reinterpret_cast<std::uintptr_t>(p);
    static std::uint16_t hints[256] = {};
    auto& hint = hints[(addr >> 11) & 255];
    const std::size_t i = hint;
    if (i < pool.count && addr-reinterpret_cast<std::uintptr_t>(pool.table[i]) < chunk)
        return i+1;
    const auto pos = upper(p);
    if (pos)
        hint = static_cast<std::uint16_t>(pos-1);
    return pos;
}

static void release(void* p) {
    if (!p)
        return;
    pthread_mutex_lock(&pool.lock);
    const auto pos = owner(p);
    if (pos) {
        Page* page = pool.table[pos-1];
        auto delta = reinterpret_cast<std::uintptr_t>(p)
                     - reinterpret_cast<std::uintptr_t>(page);
        if (delta >= sizeof(Page) && delta < chunk) {
            const auto priorBand = band(page);
#ifdef SST251_STRING_STATS
            usage.live -= page->stride;
            usage.rounded -= (page->stride+7u) & ~7u;
#endif
#ifdef SST251_STRING_BANDS
            page->used -= page->stride;
            if (!page->used) {
#else
            if (--page->used == 0) {
#endif
                if (page->prev)
                    detach(page);
                erase(pos-1);
                pthread_mutex_unlock(&pool.lock);
                std::free(page);
                return;
            }
            if (page->prev && priorBand != band(page))
                detach(page);
            if (!page->prev)
                attach(page);
            std::memcpy(p, &page->recycled, sizeof(void*));
            page->recycled = p;
            pthread_mutex_unlock(&pool.lock);
            return;
        }
    }
    pthread_mutex_unlock(&pool.lock);
    std::free(p);
}
}
