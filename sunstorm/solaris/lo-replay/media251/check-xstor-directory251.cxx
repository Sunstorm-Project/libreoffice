// SPDX-License-Identifier: MPL-2.0
// The methods and mutation loops are extracted from the generated storage.
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <unordered_map>
#include "xstor-children251.hxx"

using sal_Int32 = int;
struct OUString {
    int n;
    bool operator==(const OUString&) const = default;
    bool equalsIgnoreAsciiCase(OUString other) const { return n == -other.n; }
};
struct Hash { size_t operator()(OUString s) const { return s.n; } };
namespace container { struct NoSuchElementException {}; }
namespace io { struct IOException {}; }
namespace uno {
struct RuntimeException {};
template<class T> struct Sequence: std::vector<T> {
    using std::vector<T>::vector;
    T* getArray(){return this->data();}
};
}
namespace embed::StorageFormats { constexpr int OFOPXML=2; }
namespace osl {
struct MutexGuard {
    static inline int entries=0;
    int& depth;
    explicit MutexGuard(int& lock):depth(lock){++depth;++entries;}
    ~MutexGuard(){--depth;}
};
}
#define SAL_WARN_IF(...) ((void)0)
struct Handles {
    bool m_pAntiImpl = false;
    std::vector<int> m_aReadOnlyWrapVector, m_aInputStreamsVector;
};
struct SotElement_Impl {
    static inline int alive=0;
    OUString m_aOriginalName;
    bool m_bIsInserted, m_bIsRemoved, m_bIsStorage=false;
    std::unique_ptr<Handles> m_xStream,m_xStorage;
    SotElement_Impl(OUString name,bool add,bool gone)
        :m_aOriginalName(name),m_bIsInserted(add),m_bIsRemoved(gone) {++alive;}
    ~SotElement_Impl(){--alive;}
};
#include "lookup.inc"
struct OStorage_Impl {
    struct Mutex {int depth=0; int& GetMutex(){return depth;}} lock;
    Mutex* m_xMutex=&lock;
    bool m_bRepairPackage=false,m_bIsModified=false,m_bBroadcastModified=false;
    bool m_bListCreated=false;
    int reads=0,m_nVisible251=0;
    std::unordered_map<OUString,StorageChildren251,Hash> m_aChildrenMap;
    std::vector<SotElement_Impl*> m_aDeletedVector;
    ~OStorage_Impl(){
        for (auto& pair:m_aChildrenMap) for(auto p:pair.second) delete p;
        for(auto p:m_aDeletedVector) delete p;
    }
    void ReadContents();
    void ReadContentsLocked251(const osl::MutexGuard& guard){
        assert(&guard.depth==&lock.depth && lock.depth==1);
        ++reads;m_bListCreated=true;
    }
    bool HasChildrenLocked251(const osl::MutexGuard&);
    SotElement_Impl* FindElement(const OUString&);
    SotElement_Impl* FindElementLocked251(const osl::MutexGuard&,const OUString&);
    void RemoveElement(const OUString&,SotElement_Impl*);
    uno::Sequence<OUString> GetElementNamesLocked251(const osl::MutexGuard&);
    static void ClearElement(SotElement_Impl* p){p->m_xStream.reset();p->m_xStorage.reset();}
    SotElement_Impl* add(int n,bool inserted=false,bool gone=false){
        OUString aName{n};
        auto xNewElement=std::make_unique<SotElement_Impl>(aName,inserted,gone);
        auto p=xNewElement.get();
#include "read.inc"
        return p;
    }
    void revert(){
#include "revert.inc"
    }
    void removeByName(OUString){assert(false);}
    void RemoveStreamRelInfo(OUString){assert(false);}
    void purge(){
        bool m_bCommited=false,m_bIsRoot=false;
        int m_nStorageType=0;
        auto xNewPackageFolder=this;
#include "purge.inc"
    }
};
#include "methods.inc"

static void names(OStorage_Impl& store,std::vector<int> wanted){
    std::vector<int> actual;
    osl::MutexGuard guard(store.lock.GetMutex());
    for(auto key:store.GetElementNamesLocked251(guard))actual.push_back(key.n);
    std::sort(actual.begin(),actual.end());
    assert(wanted==actual && store.HasChildrenLocked251(guard)==!wanted.empty());
    assert(store.reads==1);
}
static void exercise(){
    OStorage_Impl parent,child;
    names(parent,{});
    auto keep=parent.add(1);
    names(child,{});
    auto inserted=child.add(1,true);
    auto original=child.add(1);
    child.add(1,false,true);
    child.add(2,true);
    auto guarded=child.add(3);
    child.add(4,true);
    child.add(5,true);
    names(child,{1,1,2,3,4,5});
    guarded->m_xStream=std::make_unique<Handles>();
    guarded->m_xStream->m_aInputStreamsVector.push_back(1);
    try {truncateChildren251(child);assert(false);} catch(io::IOException const&){}
    names(child,{1,1,2,3,4,5});
    assert(!child.m_bIsModified && !child.m_bBroadcastModified);
    guarded->m_xStream.reset();
    child.m_bRepairPackage=true;
    assert(child.FindElement({-1})==inserted);
    child.RemoveElement({-1},inserted);
    assert(child.FindElement({-1})==original);
    child.RemoveElement({-1},original);
    try {child.RemoveElement({-1},original);assert(false);} catch(container::NoSuchElementException const&){}
    try {child.RemoveElement({77},guarded);assert(false);} catch(container::NoSuchElementException const&){}
    names(child,{2,3,4,5});
    truncateChildren251(child);
    assert(child.m_bIsModified && child.m_bBroadcastModified);
    names(child,{});
    names(parent,{1});
    assert(parent.FindElement({1})==keep);
    child.m_aDeletedVector.push_back(new SotElement_Impl({6},false,true));
    child.revert();
    names(child,{1,1,3,6});
    child.RemoveElement({1},child.FindElement({1}));
    names(child,{1,3,6});
    child.purge();
    names(child,{1,3,6});
    truncateChildren251(child);
    child.purge();
    names(child,{});
    assert(child.m_aChildrenMap.empty());
    for(int i=0;i<4096;++i)child.add(i+1,(i%2)==0);
    const int before=osl::MutexGuard::entries;
    for(int i=0;i<4096;++i){
        osl::MutexGuard guard(child.lock.GetMutex());
        assert(child.FindElementLocked251(guard,{i+1}));
    }
    assert(osl::MutexGuard::entries-before==4096 && child.lock.depth==0);
    {
        osl::MutexGuard guard(child.lock.GetMutex());
        assert(child.GetElementNamesLocked251(guard).size()==4096 && child.reads==1);
        OStorage_Impl nested;
        nested.ReadContents();
        assert(nested.reads==1 && nested.lock.depth==0 && child.lock.depth==1);
    }
    truncateChildren251(child);
    child.purge();
    names(child,{});
}
int main(){
    exercise();
    assert(!SotElement_Impl::alive);
    std::puts("Nested storage ownership, enumeration, truncation, removal, purge and revert passed");
}
