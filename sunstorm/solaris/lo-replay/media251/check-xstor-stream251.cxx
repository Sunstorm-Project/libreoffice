// SPDX-License-Identifier: MPL-2.0
// Exercise the generated package stream methods with counted UNO out parameters.
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <memory>
#include <optional>
#include <vector>
using sal_Int8 = signed char;
using sal_Int32 = int;
using Bytes = std::vector<sal_Int8>;
constexpr int MAX_STORCACHE_SIZE = 30000;
#define TOOLS_INFO_EXCEPTION(...)
namespace uno {
struct Exception {};
constexpr int UNO_SET_THROW = 1;
template<class T> struct Reference : std::shared_ptr<T> {
    using Base = std::shared_ptr<T>;
    Reference() = default;
    Reference(T* p):Base(p){}
    Reference(const Reference&)=default;
    Reference& operator=(const Reference&)=default;
    Reference(const Reference& r,int):Base(r){assert(r);}
    bool is()const{return bool(*this);}
    void clear(){this->reset();}
};
static int peak,live;
template<class T> struct Sequence {
    std::vector<T> data;
    explicit Sequence(int n=0){realloc(n);}
    ~Sequence(){live-=getLength();}
    void realloc(int n){
        live+=n-getLength();
        peak=std::max(peak,live);
        data.resize(n);
    }
    int getLength()const{return int(data.size());}
    const T* getConstArray()const{return data.data();}
};
}
namespace rtl {using uno::Reference;}
namespace io {
struct IOException:uno::Exception {};
struct XInputStream {
    Bytes data;
    int pos=0,fail=0;
    virtual ~XInputStream()=default;
    int readBytes(uno::Sequence<sal_Int8>& dst,int n);
};
struct Memory : std::enable_shared_from_this<Memory> {
    Bytes data;
    int pos=0;
    uno::Reference<Memory> getOutputStream(){
        uno::Reference<Memory> r;
        static_cast<std::shared_ptr<Memory>&>(r)=shared_from_this();
        return r;
    }
    void writeBytes(const uno::Sequence<sal_Int8>& seq){data=seq.data;pos=int(data.size());}
    void seek(int n){pos=n;}
};
using XOutputStream=Memory;
using XSeekable=Memory;
}
namespace packages {struct WrongPasswordException:uno::Exception {};}
namespace comphelper {
using UNOMemoryStream=io::Memory;
struct ByteReader {virtual int readSomeBytes(sal_Int8*,int)=0;};
}
namespace css {namespace uno=::uno; namespace io=::io;}
static int prefixAtTail;
int io::XInputStream::readBytes(uno::Sequence<sal_Int8>& dst,int n){
    if(fail==1)throw packages::WrongPasswordException();
    if(fail==2 && pos)throw io::IOException();
    if(fail==3)return n+1;
    if(pos==30001)prefixAtTail=uno::live;
    n=std::min(n,int(data.size())-pos);
    dst.realloc(n);
    std::copy_n(data.begin()+pos,n,dst.data.begin());
    pos+=n;
    return n;
}
struct Fragmented : io::XInputStream,comphelper::ByteReader {
    int readSomeBytes(sal_Int8* p,int n) override {
        if(pos==30001)prefixAtTail=uno::live;
        n=std::min({n,37,int(data.size())-pos});
        std::copy_n(data.begin()+pos,n,p);
        pos+=n;
        return n;
    }
};
struct SvStream {
    Bytes data;
    static inline int failAt=-1;
    bool bad()const{return false;}
    size_t WriteBytes(const sal_Int8* bytes,size_t count){
        if(int(data.size())==failAt)return 0;
        data.insert(data.end(),bytes,bytes+count);
        return count;
    }
};
enum class StreamMode{READWRITE};
struct Temp {
    SvStream stream;
    SvStream* GetStream(StreamMode){return &stream;}
};
struct Package {
    int opens=0,fail=0;
    bool missing=false,fragment=false;
    Bytes payload;
    uno::Reference<io::XInputStream> getDataStream(){
        ++opens;
        if(missing)return {};
        uno::Reference<io::XInputStream> p=fragment?new Fragmented:new io::XInputStream;
        p->data=payload;
        p->fail=fail;
        return p;
    }
};
struct OWriteStream_Impl {
    Package* m_xPackageStream;
    std::optional<Temp> m_oTempFile;
    uno::Reference<io::Memory> m_xCacheStream;
    explicit OWriteStream_Impl(Package& p):m_xPackageStream(&p){}
    void CleanCacheStream(){m_xCacheStream.clear();}
#ifdef TRIAL
    void FillTempGetFileName(bool=false);
    void GetFilledTempFileIfNo(const uno::Reference<io::XInputStream>&,uno::Sequence<sal_Int8>* = nullptr);
#else
    uno::Reference<io::Memory> m_xCacheSeek;
    void FillTempGetFileName();
    void GetFilledTempFileIfNo(const uno::Reference<io::XInputStream>&);
#endif
    struct Parent {bool m_bIsModified=false;} parent;
    Parent* m_pParent=&parent;
    bool m_bHasDataToFlush=false;
    uno::Reference<io::Memory> GetTempFileAsStream(){
        FillTempGetFileName();
        return m_xCacheStream;
    }
    void openWrite();
    void seekable();
};
#include "streams.inc"
template<class Error> void fails(OWriteStream_Impl& item){
    try{item.seekable();assert(false);}catch(const Error&){}
    assert(!item.m_oTempFile && !item.m_xCacheStream && uno::live==0);
}
int main(){
    for(bool missing:{false,true}){
        Package provider;
        provider.missing=missing;
        OWriteStream_Impl entry(provider);
        entry.openWrite();
        assert(entry.m_bHasDataToFlush==missing && entry.parent.m_bIsModified==missing);
        assert(entry.m_xCacheStream.is()==missing && !entry.m_oTempFile);
#ifdef TRIAL
        assert(provider.opens==1);
#else
        assert(provider.opens==1+int(missing));
#endif
    }
    for(bool fragmented : {false,true}){
        for(int size : {0,1,4096,8192,29999,30000,30001,30002,38193,64001,150000}){
            Package p;
            p.fragment=fragmented;
            for(int i=0;i<size;++i)p.payload.push_back(sal_Int8(i%127));
            OWriteStream_Impl s(p);
            uno::peak=0;
            prefixAtTail=-1;
            s.seekable();
            s.seekable();
            assert(uno::live==0);
            assert(s.m_oTempFile.has_value()==(size>30000));
            assert(s.m_xCacheStream.is()==(size<=30000));
            const auto& result=s.m_oTempFile?s.m_oTempFile->stream.data:s.m_xCacheStream->data;
#ifdef TRIAL
            assert(result==p.payload && p.opens==1);
            assert(uno::peak==std::min(size,30001));
            if(size>30000)assert(prefixAtTail==0);
#else
            assert(p.opens==2 && uno::peak>=30001);
            if(fragmented && size>30038)assert(result.size()==30038);
            else assert(result==p.payload);
#endif
            if(size==1 || size==64001)
                std::printf("fragmented %d entry %d opens %d peak sequence payload %d copied %zu\n",
                            fragmented,size,p.opens,uno::peak,result.size());
        }
    }
    Package p;
    OWriteStream_Impl item(p);
    p.missing=true;
    fails<io::IOException>(item);
    p.missing=false;
    p.payload.resize(54000);
    p.fail=1;
    fails<packages::WrongPasswordException>(item);
#ifdef TRIAL
    for(int f:{2,3}){
        p.fail=f;
        fails<io::IOException>(item);
    }
    p.fail=0;
    for(int offset:{0,30001,38193}){
        SvStream::failAt=offset;
        fails<io::IOException>(item);
    }
    SvStream::failAt=-1;
    item.seekable();
    assert(item.m_oTempFile->stream.data==p.payload);
    Package empty;
    empty.missing=true;
    OWriteStream_Impl inserted(empty);
    inserted.FillTempGetFileName();
    assert(empty.opens==1 && inserted.m_xCacheStream && !inserted.m_oTempFile);
#endif
}
