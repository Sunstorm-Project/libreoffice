#pragma once
#include <algorithm>
#include <map>
#include <vector>
#include <mutex>
#include <memory>
#include <cstddef>
#include <cstdlib>

namespace configmgr {
// Keep stable node addresses. Pages are ordinary allocator blocks, not mmap.
// Share the allocation code across all node and directory types. Each
// still has its own lock, live slots and page lists. A slot contains a
// link only between destruction of its object and reuse of the storage.
struct PagePool251 {
    struct Link { Link* next; };
    const std::size_t width, capacity;
    PagePool251(std::size_t bytes, std::size_t slots) noexcept :
        width(bytes), capacity(slots) {}
    struct Page {
        alignas(std::max_align_t) unsigned char slots[4000];
        Link *free=nullptr;
        Page *prev=nullptr,*next=nullptr;
        std::size_t issuedBytes=0,used=0;
    };
    std::mutex guard;
    // Binary search touches only this dense directory until the final
    // owner is known. slots is the first member of a standard-layout Page.
    static_assert(offsetof(Page,slots)==0);
    std::vector<Page*> index;
    Page *available[4]{};
    // Avoid a software unsigned divide on SPARC V7. Full pages are
    // outside all lists, so band() only has to classify partial pages.
    unsigned band(std::size_t used) const {
        const auto count=capacity;
        if(used >= (count+1)/2)return used >= (3*count+3)/4 ? 3 : 2;
        return used >= (count+3)/4 ? 1 : 0;
    }
    auto upper(void* ptr) {
        return std::upper_bound(index.begin(),index.end(),ptr,std::less<void*>());
    }
    void push(Page *p){
        Page*& head=available[band(p->used)];
        p->prev=nullptr;
        p->next=head;
        if(head)head->prev=p;
        head=p;
    }
    void unlink(Page *p){
        if(p->prev)p->prev->next=p->next;
        else available[band(p->used)]=p->next;
        if(p->next)p->next->prev=p->prev;
    }
    void *get(){
        std::lock_guard<std::mutex> hold(guard);
        Page* head=nullptr;
        for(int i=3;i>=0 && !head;--i)head=available[i];
        if(!head){
            std::unique_ptr<Page> p(new Page);
            index.insert(upper(p.get()),p.get());
            head=p.release();
            push(head);
        }
        Page *p=head;
        void* s;
        if(p->free) {
            s=p->free;
            p->free=p->free->next;
        } else {
            // Advance by addition. A variable multiply on SPARC V7
            // would call the runtime for each new or released slot.
            s=p->slots + p->issuedBytes;
            p->issuedBytes+=width;
        }
        const auto next=p->used+1;
        if(next==capacity || band(next)!=band(p->used)){
            unlink(p);
            ++p->used;
            if(next<capacity)push(p);
        }else ++p->used;
        return s;
    }
    void put(void *ptr) noexcept {
        if(!ptr)return;
        std::lock_guard<std::mutex> hold(guard);
        auto it=upper(ptr);
        if(it==index.begin())std::abort();
        Page *p=*--it;
        if(!std::less<void*>()(ptr,p->slots+p->issuedBytes))std::abort();
        const bool move=p->used==1 || p->used==capacity || band(p->used-1)!=band(p->used);
        if(move && p->used!=capacity)unlink(p);
        if(!--p->used){
            index.erase(it);
            if(index.empty())std::vector<Page*>().swap(index);
            delete p;
        }else{
            if(move)push(p);
            p->free=::new(ptr) Link{p->free};
        }
    }
};
template<class T> struct Pages251 final : PagePool251 {
    union Slot { alignas(T) unsigned char bytes[sizeof(T)]; Link link; };
    static constexpr std::size_t count=sizeof(Page::slots)/sizeof(Slot);
    static_assert(count>1 && alignof(Slot)<=alignof(Page));
    Pages251() noexcept : PagePool251(sizeof(Slot),count) {}
    // Config objects can outlive global destructors. Empty pages still return.
    static Pages251 &pool(){static auto *p=new Pages251;return *p;}
};
template<class T> struct Compact251 {
    using value_type=T;
    Compact251() noexcept=default;
    template<class U> Compact251(const Compact251<U>&) noexcept {}
    T *allocate(std::size_t n){
        return n==1 ? static_cast<T*>(Pages251<T>::pool().get()) : std::allocator<T>().allocate(n);
    }
    void deallocate(T *p,std::size_t n) noexcept {
        if(n==1)Pages251<T>::pool().put(p);
        else std::allocator<T>().deallocate(p,n);
    }
    template<class U> bool operator==(const Compact251<U>&) const noexcept {return true;}
};
}
