// Small RTL string storage for the private Solaris SAL build.
// Use libc for the backing chunks and for requests over 128 bytes.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <new>
#include <pthread.h>

namespace sst_strings {
constexpr std::size_t chunk = 4080;
constexpr unsigned limit = 128;
constexpr unsigned initial = 256;

struct alignas(8) Page {
    Page* next;
    Page** prev;
    void* recycled;
    unsigned short used, cursor, stride;
};

struct Pool {
    pthread_mutex_t lock;
    Page* available[limit/8][2];
    Page* local[initial];
    Page** table;
    std::size_t count, capacity;
};

static Pool pool = { PTHREAD_MUTEX_INITIALIZER, {}, {}, pool.local, 0, initial };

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
        // Each indexed chunk occupies 4080 bytes, so twice the pointer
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

static bool dense(Page* page) {
    return std::size_t(page->used) * page->stride >= (chunk-sizeof(Page))*3/4;
}

static void attach(Page* page) {
    Page** head = &pool.available[page->stride/8 - 1][dense(page)];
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
    unsigned slot = (size - 1) / 8;
    pthread_mutex_lock(&pool.lock);
    // Fill mostly occupied chunks first so sparse ones can drain.
    Page* page = pool.available[slot][1];
    if (!page)
        page = pool.available[slot][0];
    if (!page) {
        void* memory = std::malloc(chunk);
        if (!memory) {
            pthread_mutex_unlock(&pool.lock);
            return nullptr;
        }
        page = new (memory) Page{};
        page->stride = (slot + 1) * 8;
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
    const bool wasDense = dense(page);
    ++page->used;
    if (!page->recycled && page->cursor + page->stride > chunk)
        detach(page);
    else if (wasDense != dense(page)) {
        detach(page);
        attach(page);
    }
    pthread_mutex_unlock(&pool.lock);
    return result;
}

static void release(void* p) {
    if (!p)
        return;
    pthread_mutex_lock(&pool.lock);
    const auto pos = upper(p);
    if (pos) {
        Page* page = pool.table[pos-1];
        auto delta = reinterpret_cast<std::uintptr_t>(p)
                     - reinterpret_cast<std::uintptr_t>(page);
        if (delta >= sizeof(Page) && delta < chunk) {
            const bool wasDense = dense(page);
            if (--page->used == 0) {
                if (page->prev)
                    detach(page);
                erase(pos-1);
                pthread_mutex_unlock(&pool.lock);
                std::free(page);
                return;
            }
            if (page->prev && wasDense != dense(page))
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
