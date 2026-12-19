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
    // Binary search touches only this dense directory until the final
    // owner is known. slots is the first member of a standard-layout Page.
    static_assert(offsetof(Page,slots)==0);
    std::vector<Page*> index;
    Page *available[4]{};
    // Avoid a software unsigned divide on SPARC V7. Full pages are
    // outside all lists, so band() only has to classify partial pages.
    static unsigned band(std::size_t used) {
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
        Slot *s=p->free;
        if(s)p->free=s->next;
        else s=&p->slots[p->issued++];
        const auto next=p->used+1;
        if(next==count || band(next)!=band(p->used)){
            unlink(p);
            ++p->used;
            if(next<count)push(p);
        }else ++p->used;
        return s;
    }
    void put(void *ptr) noexcept {
        if(!ptr)return;
        std::lock_guard<std::mutex> hold(guard);
        auto it=upper(ptr);
        if(it==index.begin())std::abort();
        Page *p=*--it;
        if(!std::less<void*>()(ptr,p->slots+p->issued))std::abort();
        const bool move=p->used==1 || p->used==count || band(p->used-1)!=band(p->used);
        if(move && p->used!=count)unlink(p);
        if(!--p->used){
            index.erase(it);
            if(index.empty())std::vector<Page*>().swap(index);
            delete p;
        }else{
            if(move)push(p);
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
