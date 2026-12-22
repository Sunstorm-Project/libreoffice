// SPDX-License-Identifier: MPL-2.0
// The actual constructors, refill and transfer methods are taken from SAL.
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <memory>
#include <pthread.h>
#include <random>
#include <string>
#include <sys/mman.h>
#include <unistd.h>
#include <vector>

using sal_uInt64 = uint64_t;
using sal_Int32 = int32_t;
using sal_uInt8 = uint8_t;
using OString = std::string;
static std::string operator""_ostr(const char* s, size_t n) { return {s,n}; }
using oslFileError = int;
constexpr int osl_File_E_None=0, osl_File_E_BADF=EBADF, osl_File_E_INVAL=EINVAL,
    osl_File_E_SPIPE=ESPIPE, osl_File_E_NOMEM=ENOMEM, osl_File_E_IO=EIO, osl_File_E_AGAIN=EAGAIN;
static int oslTranslateFileError(int e) { return e; }
namespace sal { template<class T, class U> T static_int_cast(U n) { return static_cast<T>(n); } }
namespace o3tl { using std::make_unsigned_t; template<class T> auto make_unsigned(T n) { return make_unsigned_t<T>(n); } }
enum State : unsigned { Seekable=1, Readable=2, Writeable=4, Modified=8 };
static State operator|(State a, State b) { return State(unsigned(a)|unsigned(b)); }
static void operator|=(State& a, State b) { a=a|b; }
static void operator&=(State& a, unsigned b) { a=State(a&b); }
struct sal_Sequence { int nElements; char* elements; };
static void rtl_byte_sequence_realloc(sal_Sequence** s, int n) {
    (*s)->nElements=n;
    (*s)->elements=static_cast<char*>(realloc((*s)->elements, std::max(1,n)));
}
static void rtl_byte_sequence_constructNoDefault(sal_Sequence** s,int n) {
    *s = new sal_Sequence{};
    rtl_byte_sequence_realloc(s,n);
}
static size_t page, calls, live;
static bool fail;
static void* allocate(size_t n, size_t size) {
    assert(size==page && n==1);
    ++calls;
    if (fail) return nullptr;
    ++live;
    return calloc(n,size);
}
static void release(void* p) { if (p) { assert(live); --live; free(p); } }
#define SAL_INFO(...)
#define SAL_WARN_IF(...)
#define calloc allocate
#define free release
#define sysconf(which) page
#include "methods.inc"
#undef sysconf
#undef free
#undef calloc

static void exercise(bool demand) {
    std::vector<unsigned char> expected(6*page);
    std::mt19937 rng(381);
    for(auto& b:expected) b=rng();
    int fd=open("fixture",O_RDWR|O_CREAT|O_TRUNC,0600);
    assert(fd>=0 && write(fd,expected.data(),expected.size())==ssize_t(expected.size()));
    using Handle=FileHandle_Impl;
    calls=0;
    for (unsigned total : {13u,14u}) {
        assert(!live);
        std::vector<std::unique_ptr<Handle>> handles;
        for (unsigned i=0;i<total;++i) {
            handles.emplace_back(std::make_unique<Handle>(fd));
            auto p=mmap(nullptr,page,PROT_READ,MAP_PRIVATE,fd,0);
            assert(p!=MAP_FAILED && memcmp(p,expected.data(),page)==0);
            assert(munmap(p,page)==0);
        }
        assert(live==(demand ? 0u : total));
        printf("%s page=%zu handles=%u mapped buffer bytes=%zu\n",demand?"demand":"control",page,total,live*page);
    }
    assert(live==0);
    calls=0;
    sal_uInt64 count=0;
    std::vector<unsigned char> buf(2*page);
    {
        Handle h(fd);
        h.m_state|=State::Writeable;
        assert(!h.readFileAt(0,buf.data(),0,&count) && count==0);
        assert(!h.writeFileAt(0,buf.data(),0,&count) && count==0);
        assert(!h.readFileAt(11,buf.data(),page,&count) && count==page);
        assert(!memcmp(buf.data(),expected.data()+11,page));
        assert(!h.writeFileAt(11,buf.data(),page,&count) && count==page);
        assert(calls==(demand ? 0u : 1u));
        for(int i=0;i<4000;++i) {
            size_t len = i==0 ? 7 : rng()%buf.size();
            size_t pos = rng()%(expected.size()-len+1);
            if(rng()&1) {
                assert(!h.readFileAt(pos,buf.data(),len,&count));
                assert(count==len && !memcmp(expected.data()+pos,buf.data(),len));
            } else {
                memset(buf.data(),i&255,len);
                assert(!h.writeFileAt(pos,buf.data(),len,&count));
                assert(count==len);
                memcpy(expected.data()+pos,buf.data(),len);
            }
        }
        assert(!h.syncFile() && calls==1);
        assert(!h.readFileAt(expected.size(),buf.data(),5,&count) && !count);
    }
    std::vector<unsigned char> actual(expected.size());
    assert(pread(fd,actual.data(),actual.size(),0)==ssize_t(actual.size()) && actual==expected);
    {
        int fds[2];
        assert(!pipe(fds));
        Handle a(fds[0]),b(fds[1]);
        a.m_state=State::Readable;
        b.m_state=State::Writeable;
        assert(!b.writeFileAt(0,"abc",3,&count) && count==3);
        assert(!a.readFileAt(0,buf.data(),3,&count) && count==3 && !memcmp(buf.data(),"abc",3));
        assert(!demand || !live);
        assert(!close(fds[0]) && !close(fds[1]));
    }
    for (auto delimiter : {std::string("\r\n"), std::string("\n"), std::string("\r")}) {
        for (auto len : {0ul, 7ul, page-2, page-1, page, page+1, 3*page-1}) {
            std::string line(len,'X'), contents=line+delimiter+"second\nthird";
            assert(!ftruncate(fd,0) && pwrite(fd,contents.data(),contents.size(),0)==ssize_t(contents.size()));
            Handle h(fd);
            sal_Sequence* s=nullptr;
            size_t pos=0;
            for (auto& value:std::vector<std::string>{line,"second","third"}) {
                count=0;
                assert(!h.readLineAt(pos,&s,&count));
                if (!demand && delimiter[0]=='\r' && !pos) {
                    if (len==7 && delimiter=="\r\n")
                        assert(count==8); // Original stops on the LF.
                    if (len==page-1) {
                        printf("original CR boundary returned %d, consumed %llu\n",
                               s->nElements,(unsigned long long)count);
                        assert(s->nElements==2*page-1 && count==2*page);
                    }
                    break;
                }
                assert(std::string(s->elements,s->nElements)==value);
                pos+=count;
                if(value==line)assert(pos==len+delimiter.size());
            }
            if(demand || delimiter=="\n") {
                assert(pos==contents.size() && live==1);
                count=0;
                assert(h.readLineAt(pos,&s,&count)==EAGAIN && count==0);
            }
            free(s->elements);
            delete s;
        }
    }
    if(demand) {
        for (auto end : {std::string("\r"),std::string("\n"),std::string("\r\n")}) {
            std::string input=end+end;
            assert(!ftruncate(fd,0) && pwrite(fd,input.data(),input.size(),0)==ssize_t(input.size()));
            Handle h(fd);
            sal_Sequence* s=nullptr;
            for (size_t pos : {size_t(0),end.size()}) {
                count=0;
                assert(!h.readLineAt(pos,&s,&count) && count==end.size() && s->nElements==0);
            }
            count=0;
            assert(h.readLineAt(input.size(),&s,&count)==EAGAIN && count==0);
            free(s->elements);
            delete s;
        }
        assert(!ftruncate(fd,0) && pwrite(fd,"example\n",8,0)==8);
        for(int op=0;op<3;++op) {
            Handle h(fd);
            h.m_state|=State::Writeable;
            sal_Sequence* s=nullptr;
            auto test=[&]() {
                count=0;
                if(op==0) return h.readFileAt(0,buf.data(),7,&count);
                if(op==1) return h.writeFileAt(0,"X",1,&count);
                return h.readLineAt(0,&s,&count);
            };
            fail=true;
            assert(test()==ENOMEM && !count && !h.m_buffer && h.m_bufptr==-1 && !h.getPos());
            fail=false;
            assert(!test() && count && !h.syncFile() && live==1);
            if(s) {free(s->elements);delete s;}
        }
    }
    assert(!live && !close(fd));
}
int main(int argc,char**argv) {
    assert(argc==2);
    for(size_t n:{4096,8192}) { page=n;exercise(std::string(argv[1])=="demand"); }
}
