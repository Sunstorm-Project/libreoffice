// SPDX-License-Identifier: MPL-2.0
// Exercise original and generated methods with counted storage primitives.
#include <cassert>
#include <cstdio>
#include <string>
#include <utility>
#define SAL_CALL
#define SAL_INFO(...)
#define TOOLS_INFO_EXCEPTION(...)
using sal_Bool = bool;
using sal_Int32 = int;
using sal_Int64 = long long;
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const {return empty();}
};
bool operator==(const OUString& s,const char* p){return s.compare(std::u16string(p,p+std::char_traits<char>::length(p)))==0;}
OUString operator""_ustr(const char16_t* s, size_t n){return {s,n};}
namespace osl {
struct MutexGuard {
    static inline unsigned entries=0;
    int& depth;
    explicit MutexGuard(int& n):depth(n){++depth;++entries;}
    ~MutexGuard(){--depth;}
};
}
struct Lock {int depth=0;int& GetMutex(){return depth;}};
namespace uno {
struct Exception {};
struct RuntimeException : Exception {};
struct XInterface {};
struct Any {explicit Any(int n){assert(n==9);}};
constexpr int UNO_SET_THROW=1, UNO_QUERY_THROW=2;
template<class T> struct Reference {
    T* p=nullptr;
    Reference()=default;
    Reference(T* value):p(value){}
    bool is()const{return p;}
    T* operator->()const{return p;}
    void set(T* value,int){if(!value)throw RuntimeException();p=value;}
    void set(Reference<T> r,int how){set(r.p,how);}
};
}
namespace cppu {int getCaughtException(){return 9;}}
namespace io {
struct XInputStream {};
struct NotConnectedException {};
struct XStream {
    bool input=true,output=true,badSeek=false;
    int position=0;
    XStream* getInputStream(){return input?this:nullptr;}
    XStream* getOutputStream(){return output?this:nullptr;}
    void seek(int n){if(badSeek)throw uno::RuntimeException();position=n;}
    int getPosition(){return position;}
};
}
namespace lang {
struct DisposedException {};
struct IllegalArgumentException:uno::Exception {
    IllegalArgumentException(OUString,uno::Reference<uno::XInterface>,int){}
};
struct WrappedTargetRuntimeException {
    OUString message;
    WrappedTargetRuntimeException(OUString msg,uno::Reference<io::XInputStream>,uno::Any):message(msg){}
};
}
namespace comphelper::OStorageHelper {
bool IsValidZipEntryFileName(const OUString& name,bool){return name!=u"/";}
}
namespace embed {
struct InvalidStorageException:uno::Exception {};
namespace StorageFormats {constexpr int OFOPXML=1;}
}
namespace container {struct NoSuchElementException:uno::Exception {};}
struct SotElement_Impl {bool m_bIsStorage=false;};
struct Directory {
    Lock lock;
    SotElement_Impl entry;
    SotElement_Impl* FindElementLocked251(const osl::MutexGuard& g,const OUString& name){
        assert(&g.depth==&lock.depth && (g.depth==1 || g.depth==2));
        if(name==u"error")throw uno::Exception();
        if(name==u"absent")return nullptr;
        if(name==u"invalid")throw embed::InvalidStorageException();
        if(name==u"runtime")throw uno::RuntimeException();
        return &entry;
    }
    SotElement_Impl* FindElement(const OUString& name){
        assert(lock.depth==1);
        osl::MutexGuard guard(lock.depth);
        return FindElementLocked251(guard,name);
    }
};
struct OStorage {
    Directory* m_pImpl;
    Lock* m_xSharedMutex;
    int m_nStorageType=1;
    bool elementKind251(const OUString&,bool);
    bool isStreamElement(const OUString&);
    bool isStorageElement(const OUString&);
};
constexpr int MAX_STORCACHE_SIZE=32;
struct Stream {
    io::XStream* backing=nullptr;
    int opens=0;
    uno::Reference<io::XStream> m_xCacheStream;
    struct Temp {bool has_value()const{return false;}} m_oTempFile;
    bool fail=false;
    int spills=0;
    io::XStream disk;
    void GetFilledTempFileIfNo(uno::Reference<io::XStream> input){
        assert(input.p==backing && !input->position);
        ++spills;
        if(fail)throw uno::RuntimeException();
        m_xCacheStream.p=nullptr;
        backing=&disk;
    }
    io::XStream* GetTempFileAsStream(){++opens;return backing;}
};
struct OWriteStream {
    Stream* m_pImpl=nullptr;
    bool m_bInitOnDemand=true;
    int m_nInitPosition=19;
    uno::Reference<io::XStream> m_xInStream,m_xOutStream,m_xSeekable;
    void CheckInitOnDemand();
    void CheckInitOnWriteDemand(int);
    void bindStreams251();
    void DeInit(){
        m_xInStream.p=m_xOutStream.p=m_xSeekable.p=nullptr;
        m_bInitOnDemand=true;
    }
};
#include "access.inc"
template<class Error,class F> void raises(F f){
    try {f();assert(false);}catch(const Error&){}
}
int main(){
    Directory d;
    OStorage s{&d,&d.lock};
    for(bool folder:{false,true}){
        d.entry.m_bIsStorage=folder;
        assert(s.isStorageElement(u"x")==folder && s.isStreamElement(u"x")!=folder);
        auto probe=[&](const OUString& name){
            return folder?s.isStorageElement(name):s.isStreamElement(name);
        };
        for(auto bad:{u"",u"/",u"_rels"})
            raises<lang::IllegalArgumentException>([&]{probe(bad);});
        raises<container::NoSuchElementException>([&]{probe(u"absent");});
        raises<embed::InvalidStorageException>([&]{probe(u"invalid");});
        raises<uno::RuntimeException>([&]{probe(u"runtime");});
        try {probe(u"error");assert(false);}
        catch(const lang::WrappedTargetRuntimeException& e){
            assert(e.message==(folder?u"can't detect whether it is a storage":u"Can't detect whether it is a stream!"));
        }
        s.m_pImpl=nullptr;
        raises<lang::DisposedException>([&]{probe(u"x");});
        s.m_pImpl=&d;
        assert(d.lock.depth==0);
    }
    const auto before=osl::MutexGuard::entries;
    for(int i=0;i<4096;++i){
        d.entry.m_bIsStorage=i%2;
        assert(s.isStorageElement(u"x")==bool(i%2));
    }
    const auto total=osl::MutexGuard::entries-before;
#ifdef TRIAL
    assert(total==4096);
#else
    assert(total==8192);
#endif
    std::printf("4096 warm type checks, %u guard acquisitions\n",total);
    for(bool writing:{false,true}){
        OWriteStream w;
        auto init=[&]{if(writing)w.CheckInitOnWriteDemand(7);else w.CheckInitOnDemand();};
        raises<lang::DisposedException>(init);
        Stream backend;
        w.m_pImpl=&backend;
        init();
        assert(w.m_bInitOnDemand);
        io::XStream stream;
        backend.backing=&stream;
        stream.input=false;
        raises<uno::RuntimeException>(init);
        stream.input=true;stream.output=false;
        raises<uno::RuntimeException>(init);
        stream.output=true;stream.badSeek=true;
        raises<uno::RuntimeException>(init);
        assert(w.m_bInitOnDemand && w.m_nInitPosition==19);
        stream.badSeek=false;
        init();
        assert(stream.position==19 && !w.m_bInitOnDemand && !w.m_nInitPosition);
        for(int i=0;i<4096;++i)init();
        assert(backend.opens==5);
    }
    for(int size:{13,14,65536}){
        OWriteStream w;
        Stream s;
        io::XStream cache;
        s.backing=s.m_xCacheStream.p=&cache;
        w.m_pImpl=&s;
        w.CheckInitOnWriteDemand(size);
        assert(w.m_xSeekable->position==19);
#ifdef TRIAL
        assert(s.spills==(size>13));
        assert(w.m_xSeekable.p==(size>13 ? &s.disk : &cache));
        w.CheckInitOnWriteDemand(14);
        assert(s.spills==1 && w.m_xSeekable.p==&s.disk && s.disk.position==19);
#else
        assert(s.spills==0);
#endif
    }
    {
        OWriteStream w;
        Stream s;
        io::XStream cache;
        s.backing=s.m_xCacheStream.p=&cache;
        w.m_pImpl=&s;
        w.CheckInitOnDemand();
        s.fail=true;
        raises<uno::RuntimeException>([&]{w.CheckInitOnWriteDemand(14);});
#ifdef TRIAL
        assert(cache.position==19);
        s.fail=false;
        w.CheckInitOnWriteDemand(14);
        assert(s.spills==2 && s.disk.position==19);
#else
        assert(cache.position==0);
#endif
    }
    std::puts("Storage type, wrapped errors and deferred stream binding passed");
}
