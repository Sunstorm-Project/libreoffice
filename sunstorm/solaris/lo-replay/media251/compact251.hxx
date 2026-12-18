#pragma once
#include <map>
#include <mutex>
#include <memory>
#include <cstddef>
#include <cstdlib>

namespace configmgr {
// Keep stable node addresses. Pages are ordinary allocator blocks, not mmap.
template<class T> struct Pages251 {
    union Slot { alignas(T) unsigned char bytes[sizeof(T)]; Slot *next; };
    static constexpr std::size_t count=4000/sizeof(Slot);
    static_assert(count>1);
    struct Page {
        Slot slots[count];
        Slot *free=nullptr;
        Page *prev=nullptr,*next=nullptr;
        std::size_t issued=0,used=0;
    };
    std::mutex guard;
    std::map<void*,Page*,std::less<void*>> index;
    Page *head=nullptr;
    void push(Page *p){
        p->prev=nullptr;
        p->next=head;
        if(head)head->prev=p;
        head=p;
    }
    void unlink(Page *p){
        if(p->prev)p->prev->next=p->next;
        else head=p->next;
        if(p->next)p->next->prev=p->prev;
    }
    void *get(){
        std::lock_guard<std::mutex> hold(guard);
        if(!head){
            std::unique_ptr<Page> p(new Page);
            index.emplace(&p->slots[0],p.get());
            push(p.release());
        }
        Page *p=head;
        Slot *s=p->free;
        if(s)p->free=s->next;
        else s=&p->slots[p->issued++];
        if(++p->used==count)unlink(p);
        return s;
    }
    void put(void *ptr) noexcept {
        if(!ptr)return;
        std::lock_guard<std::mutex> hold(guard);
        auto it=index.upper_bound(ptr);
        if(it==index.begin())std::abort();
        Page *p=(--it)->second;
        if(!std::less<void*>()(ptr,p->slots+p->issued))std::abort();
        if(p->used--==count)push(p);
        if(!p->used){
            unlink(p);
            index.erase(it);
            delete p;
        }else{
            auto *s=::new(ptr) Slot;
            s->next=p->free;
            p->free=s;
        }
    }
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
