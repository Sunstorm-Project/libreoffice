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
constexpr unsigned buckets = 256;

struct alignas(8) Page {
    Page* hashNext;
    Page* next;
    Page** prev;
    void* recycled;
    unsigned short used, cursor, stride;
};

struct Pool {
    pthread_mutex_t lock;
    Page* available[limit/8];
    Page* table[buckets];
};

static Pool pool = { PTHREAD_MUTEX_INITIALIZER, {}, {} };

static unsigned indexOf(const void* p) {
    return (reinterpret_cast<std::uintptr_t>(p) >> 12) & (buckets - 1);
}

static void attach(Page* page) {
    Page** head = &pool.available[page->stride/8 - 1];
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
    Page* page = pool.available[slot];
    if (!page) {
        void* memory = std::malloc(chunk);
        if (!memory) {
            pthread_mutex_unlock(&pool.lock);
            return nullptr;
        }
        page = new (memory) Page{};
        page->stride = (slot + 1) * 8;
        page->cursor = sizeof(Page);
        Page*& head = pool.table[indexOf(memory)];
        page->hashNext = head;
        head = page;
        attach(page);
    }
    void* result = page->recycled;
    if (result)
        std::memcpy(&page->recycled, result, sizeof(void*));
    else {
        result = reinterpret_cast<unsigned char*>(page) + page->cursor;
        page->cursor += page->stride;
    }
    ++page->used;
    if (!page->recycled && page->cursor + page->stride > chunk)
        detach(page);
    pthread_mutex_unlock(&pool.lock);
    return result;
}

static void release(void* p) {
    if (!p)
        return;
    // malloc need not align chunks on page boundaries. A slot's owner
    // starts in the same 4 KiB interval or its immediate predecessor.
    unsigned bucket = indexOf(p);
    pthread_mutex_lock(&pool.lock);
    for (unsigned pass = 0; pass < 2; ++pass) {
        Page** link = &pool.table[(bucket-pass) & (buckets-1)];
        while (Page* page = *link) {
            auto delta = reinterpret_cast<std::uintptr_t>(p)
                         - reinterpret_cast<std::uintptr_t>(page);
            if (delta >= sizeof(Page) && delta < chunk) {
                if (--page->used == 0) {
                    if (page->prev)
                        detach(page);
                    *link = page->hashNext;
                    pthread_mutex_unlock(&pool.lock);
                    std::free(page);
                    return;
                }
                if (!page->prev)
                    attach(page);
                std::memcpy(p, &page->recycled, sizeof(void*));
                page->recycled = p;
                pthread_mutex_unlock(&pool.lock);
                return;
            }
            link = &page->hashNext;
        }
    }
    pthread_mutex_unlock(&pool.lock);
    std::free(p);
}
}
