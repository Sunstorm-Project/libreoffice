"""Compile actual generated entry reader with a bounded instrumented input."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
folder = Path('package/source/zipapi')
base = 'XBufferedThreadedStream'
support = r'''
#include <algorithm>
#include <cassert>
#include <climits>
#include <cstdint>
#include <memory>
#include <stdexcept>
#include <vector>
using sal_Int32=int32_t;
using sal_Int64=int64_t;
using sal_Int8=int8_t;
#define SAL_MAX_INT32 INT32_MAX
#define SAL_CALL
constexpr const char16_t* operator""_ustr(const char16_t* s,size_t){return s;}
namespace css::uno {
template<class T> struct Sequence: std::vector<T> {
    using std::vector<T>::vector;
    void realloc(int n){this->resize(n);}
    int getLength() const {return this->size();}
    bool hasElements() const {return !this->empty();}
    T* getArray(){return this->data();}
};
template<class T> using Reference=std::shared_ptr<T>;
}
namespace css::io {
struct IOException {explicit IOException(const char16_t*){}};
struct XInputStream {
    virtual int readBytes(css::uno::Sequence<sal_Int8>&,int)=0;
    virtual int readSomeBytes(css::uno::Sequence<sal_Int8>&,int)=0;
    virtual void skipBytes(int)=0;
    virtual int available()=0;
    virtual void closeInput()=0;
    virtual ~XInputStream()=default;
};
}
namespace cppu { template<class T> struct WeakImplHelper:T {}; }
namespace comphelper { struct ByteReader {virtual int readSomeBytes(sal_Int8*,int)=0;}; }
'''
test = r'''
struct Source : css::io::XInputStream {
    int pos=0,calls=0,limit=8192,failAt=-1,closed=0;
    static sal_Int8 byte(int i){return (i*17+5)%127;}
    int readBytes(Buffer& buf,int n) override {
        ++calls;
        assert(n>0 && n<=8192);
        buf.resize(n);
        if(pos==failAt) throw std::runtime_error("provider");
        n=std::min(n,limit);
        buf.resize(n);
        for(auto& b:buf) b=byte(pos++);
        return n;
    }
    int readSomeBytes(Buffer&,int) override {std::abort();}
    void skipBytes(int) override {std::abort();}
    int available() override {std::abort();}
    void closeInput() override {++closed;}
};
int main() {
    for(int limit : {17,8192}) {
        auto src=std::make_shared<Source>();
        src->limit=limit;
        constexpr int size=1024*1024+13;
        XBufferedThreadedStream stream(src,size);
        assert(!src->calls && stream.available()==size);
        Buffer out;
        assert(stream.readBytes(out,0)==0 && !src->calls);
        int pos=0;
        for(int count: {1,7,8191,8192,8193,35000}) {
            assert(stream.readBytes(out,count)==count);
            for(auto b:out) assert(b==Source::byte(pos++));
            stream.skipBytes(count);
            pos+=count;
            assert(stream.available()==size-pos);
            std::vector<sal_Int8> raw(count);
            assert(stream.readSomeBytes(raw.data(),count)==count);
            for(auto b:raw) assert(b==Source::byte(pos++));
        }
        stream.skipBytes(size-pos-3);
        assert(stream.readSomeBytes(out,8)==3 && out.getLength()==3);
        assert(out[2]==Source::byte(size-1));
        assert(stream.available()==0 && stream.readBytes(out,1)==0);
        stream.closeInput();
        assert(src->closed==1 && src->pos==size);
    }
    auto unused=std::make_shared<Source>();
    XBufferedThreadedStream huge(unused, sal_Int64(INT32_MAX)+1);
    assert(huge.available()==INT32_MAX);
    huge.closeInput();
    assert(!unused->calls && !huge.available());
    for(bool fail:{false,true}) {
        auto src=std::make_shared<Source>();
        if(fail) src->failAt=0; else src->limit=0;
        XBufferedThreadedStream stream(src,100000);
        for(int i=0;i<2;++i) {
            Buffer out;
            try {stream.readBytes(out,32);assert(false);}
            catch(const std::runtime_error&){assert(fail);}
            catch(const css::io::IOException&){assert(!fail);}
        }
        assert(src->calls==1);
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/folder).mkdir(parents=True)
    for suffix in ('.hxx','.cxx'):
        file=folder/(base+suffix)
        (root/file).write_bytes(subprocess.check_output(['git','show','HEAD:'+str(file)],cwd=here))
    runpy.run_path(str(here.parent/'package-demand.py'))['adapt'](root)
    h=(root/folder/(base+'.hxx')).read_text()
    s=(root/folder/(base+'.cxx')).read_text()
    cpp=support+h[h.index('typedef css::'):h.rindex('#endif')]+s[s.index('using namespace css::uno;'):]+test
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',root/'check'],
                   input=cpp,text=True,check=True)
    subprocess.run([root/'check'],check=True)
print('On-demand package stream passed partial reads, skips, boundaries, release and provider errors')
