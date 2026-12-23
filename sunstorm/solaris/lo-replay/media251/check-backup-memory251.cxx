// SPDX-License-Identifier: MPL-2.0
// Compile the real pack entry read/write methods with an in-memory file.
#include <zlib.h>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
using sal_uInt8=uint8_t;
using sal_uInt32=uint32_t;
using sal_uInt64=uint64_t;
using sal_Int64=int64_t;
constexpr int osl_File_E_None=0, osl_File_OpenFlag_Read=1, osl_Pos_Absolut=1, osl_Pos_Current=2;
namespace osl {
struct File {
    static constexpr int E_None=0;
    std::string bytes;
    size_t pos=0;
    bool opened=false, shortWrite=false, seekError=false;
    int open(int) { assert(!opened); opened=true; return 0; }
    void close() { assert(opened); opened=false; }
    int setPos(int where,sal_Int64 offset) {
        if (seekError) return 1;
        auto next=(where==osl_Pos_Current ? sal_Int64(pos) : 0)+offset;
        if (next<0 || size_t(next)>bytes.size()) return 1;
        pos=next;
        return 0;
    }
    int read(void* to, size_t n, sal_uInt64& actual) {
        actual=std::min(n,bytes.size()-pos);
        std::memcpy(to,bytes.data()+pos,actual);
        pos+=actual;
        return 0;
    }
};
}
using FileSharedPtr=std::shared_ptr<osl::File>;
using oslFileHandle=osl::File*;
int osl_setFilePos(oslFileHandle h,int mode,sal_Int64 n) { return h->setPos(mode,n); }
int osl_writeFile(oslFileHandle h, const void* p, size_t n, sal_uInt64* actual) {
    *actual=n-(h->shortWrite && n);
    h->bytes.replace(h->pos,*actual,static_cast<const char*>(p),*actual);
    h->pos+=*actual;
    return 0;
}

static size_t requested;
static std::vector<void*> live;
static void* allocate(void*,unsigned n,unsigned size) {
    requested+=size_t(n)*size;
    auto* p=std::calloc(n,size);
    assert(p);
    live.push_back(p);
    return p;
}
static void release(void*,void* p) {
    auto i=std::find(live.begin(),live.end(),p);
    assert(i!=live.end());
    live.erase(i);
    std::free(p);
}
@BEFORE@
@AFTER@

struct Pack { std::string bytes; sal_uInt32 original; size_t allocated; };
template<class Entry> Pack encode(const std::string& content, bool fail=false, bool seek=false) {
    auto input=std::make_shared<osl::File>();
    input->bytes=content;
    Entry item(content.size(),1,input,true);
    osl::File file{"prefix",6};
    file.shortWrite=fail;
    file.seekError=seek;
    auto h=&file;
    requested=0;
    bool ok=item.copy_content(h,false);
    assert(!input->opened && live.empty() && ok==!(fail || seek));
    if (!ok) return {};
    assert(file.bytes.substr(0,6)=="prefix" && file.bytes.size()==6+item.getPackFileSize());
    return {file.bytes.substr(6),item.getFullFileSize(),requested};
}
template<class Entry> bool restore(Pack p, std::string& data, bool fail=false) {
    auto input=std::make_shared<osl::File>();
    input->bytes="1234"+p.bytes;
    Entry item(p.original,1,input,false);
    item.setOffset(4);
    item.mnPackFileSize=p.bytes.size();
    osl::File target;
    target.shortWrite=fail;
    auto h=&target;
    bool ok=item.copy_content(h,true);
    assert(!input->opened);
    data=target.bytes;
    return ok;
}
static void clearControl() {
    for (auto* p: live) std::free(p);
    live.clear();
}
int main() {
    using Old=before::PackedFileEntry;
    using New=after::PackedFileEntry;
    std::string original(50000,'f'), data;
    Pack old=encode<Old>(original);
    assert(restore<Old>(old,data) && data==original && !live.empty());
    std::printf("original retained %zu allocations after restore\n",live.size());
    clearControl();
    auto broken=old;
    broken.bytes.pop_back();
    assert(restore<Old>(broken,data));
    clearControl();
    assert(!restore<New>(broken,data) && live.empty());
    broken=old; broken.bytes.push_back('x');
    assert(!restore<New>(broken,data) && live.empty());
    broken=old; broken.bytes.back()^=1;
    assert(!restore<New>(broken,data) && live.empty());
    broken=old; broken.original--;
    assert(!restore<New>(broken,data) && live.empty());
    assert(!restore<New>(old,data,true) && live.empty());
    encode<New>(original,true);

    int ties=0, count=0;
    for (int n=1; n<128; ++n) {
        std::string repeated(n,'a');
        auto a=encode<Old>(repeated);
        if (a.bytes.size()==repeated.size()) {
            assert(restore<Old>(a,data) && data!=repeated);
            auto b=encode<New>(repeated);
            assert(restore<New>(b,data) && data==repeated && live.empty());
            if (b.bytes.size()==repeated.size()) encode<New>(repeated,false,true);
            ++ties;
        }
    }
    assert(ties);
    for (size_t n: {0,1,762,763,1786,1787,3834,3835,4095,4096,4097,7930,7931,
                    8192,16122,16123,16384,32768,65535,200000}) {
        for (unsigned pattern=0; pattern<2; ++pattern) {
            std::string sample(n,'b');
            unsigned seed=123;
            if (pattern) for (char& c:sample) { seed=seed*1664525u+1013904223u; c=seed>>24; }
            auto a=encode<Old>(sample), b=encode<New>(sample);
            assert(restore<New>(a,data) && data==sample && live.empty());
            assert(restore<New>(b,data) && data==sample && live.empty());
            assert(restore<Old>(b,data) && data==sample);
            clearControl();
            if (n && n<16123) assert(b.allocated<a.allocated);
            if (!pattern) std::printf("%zu bytes requests %zu -> %zu\n",n,a.allocated,b.allocated);
            ++count;
        }
    }
    std::printf("%d cases, %d raw-length collisions, errors and both format directions passed\n",count,ties);
}
