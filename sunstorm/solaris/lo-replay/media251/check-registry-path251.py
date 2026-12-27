"""Exercise generated provider lookup code on trusted staged UNOIDL databases."""
from pathlib import Path
import subprocess
import sys
import tempfile

reader = Path(sys.argv[1]).read_text()
program = Path(sys.argv[2])
code = reader[reader.index("struct MapEntry {"):reader.index("std::vector< OUString > readAnnotations(")]
prefix = 'bool resume251(' in reader
children = 'children251[' in reader
packed = 'constexpr sal_uInt32 module251' in reader
fields = finder = ''
if prefix:
    fields = reader[reader.index('    mutable std::atomic_flag claiming251'):reader.index('    sal_uInt8 read8(')]
    finder = reader[reader.index('static sal_uInt32 findOffset251('):reader.index('rtl::Reference< Entity > UnoidlProvider::findEntity(')]
    code = code.replace('    while (mapSize != 0) {', '    ++searches;\n    while (mapSize != 0) {')
probe = r'''
#include <atomic>
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <new>
#include <set>
#include <string>
#include <vector>

static size_t allocations;
void* operator new(size_t n) {
    ++allocations;
    if (auto p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }

using sal_uInt32 = uint32_t;
using sal_uInt64 = uint64_t;
using sal_Int32 = int32_t;
using sal_Unicode = char16_t;
struct OUString : std::u16string {
    using std::u16string::u16string;
    int getLength() const { return size(); }
    bool startsWith(std::u16string_view s) const { return starts_with(s); }
    int indexOf(char c, int i) const { auto j=find(c,i); return j==npos ? -1 : int(j); }
};
size_t searches, saved, childHits, negativeHits, headers, warmHeaders;
struct Map { struct MapEntry const* begin; uint32_t size; };
struct NestedMap { Map map; std::set<Map> trace; };
uint32_t word(unsigned char const*);
struct FileFormatException { FileFormatException(int, char16_t const*) {} };
struct MappedFile {
    void const* address; uint64_t size; int uri = 0;
    ''' + fields + r'''
    int read8(size_t i) const {
        if (i>=size) throw FileFormatException(0,u"offset");
        return static_cast<unsigned char const*>(address)[i];
    }
    uint32_t read32(size_t i) const {
        ++headers;
        if (i+4>size) throw FileFormatException(0,u"offset");
        return word(static_cast<unsigned char const*>(address)+i);
    }
};
namespace rtl {
template<class T> struct Reference {
    T const* p;
    T const& operator*() const { return *p; }
    bool is() const { return p != nullptr; }
    T const* operator->() const { return p; }
};
}
auto operator""_ustr(char16_t const* s, size_t) { return s; }
uint32_t word(unsigned char const* b) {
    return b[0] | b[1]<<8 | b[2]<<16 | uint32_t(b[3])<<24;
}
struct Memory32 {
    unsigned char b[4];
    uint32_t getUnsigned32() const { return word(b); }
};
''' + code + finder + r'''
size_t leaves, modules, before, after;
void visit(MappedFile const& file, uint32_t pos, uint32_t count,
           std::vector<Map>& path, std::set<Map>& root, OUString parent = {}) {
    auto bytes = static_cast<unsigned char const*>(file.address);
    assert(pos + 8ull * count <= file.size);
    std::vector<MapEntry> entries(count);
    std::copy_n(bytes + pos, count * 8, reinterpret_cast<unsigned char*>(entries.data()));
    path.push_back({entries.data(), count});
    if (path.size() == 1) root.insert(path.front());
    auto lookup = [&](OUString const& key) {
        return findInMap({&file}, entries.data(), count, key, 1, key.size()-1);
    };
    assert(!lookup(u".") && !lookup(u".\uffff"));
    for (auto const& e: entries) {
        auto name = e.name.getUnsigned32();
        auto data = e.data.getUnsigned32();
        assert(name < file.size && data < file.size);
        OUString key = u".";
        while (name < file.size && bytes[name]) key += bytes[name++];
        assert(lookup(key) == data);
        OUString full = parent;
        if (!full.empty()) full += u'.';
        full.append(key,1);
#ifdef PREFIX251
        auto base = reinterpret_cast<MapEntry const*>(bytes+word(bytes+8));
        NestedMap top{{base,word(bytes+12)},{}};
        top.trace.insert(top.map);
        auto check = [&](OUString const& name, unsigned expected) {
            LookupPath251 pathA(top.trace), pathB(top.trace);
            MappedFile fresh{bytes,file.size};
            size_t initial = searches;
            assert(findOffset251(top,{&fresh},pathA,name)==expected);
            auto cold = searches-initial;
            initial = searches;
            auto initialHeaders=headers;
            assert(findOffset251(top,{&file},pathB,name)==expected);
            warmHeaders += headers-initialHeaders;
            auto warm = searches-initial;
            assert(cold>=warm);
            auto skipped = cold-warm;
            assert(!skipped || (name.startsWith(u"com.sun.star.") &&
                (skipped==3 || skipped==4)));
            if (skipped==4) ++childHits;
            saved += cold-warm;
            auto a=pathA.materialize(), b=pathB.materialize();
            assert(a.size()==b.size());
            for (auto m: a) assert(b.count(m) && !pathB.enter(m));
        };
        check(full,data);
#ifdef CHILDREN251
        if (full==u"com.sun.star.awt" && !bytes[data]) {
            // Cache the directory offset but never bypass bounds checks.
            std::vector<unsigned char> copy(bytes,bytes+file.size);
            std::fill_n(copy.begin()+data+1,4,0xff);
            MappedFile corrupt{copy.data(),copy.size()};
            auto start=reinterpret_cast<MapEntry const*>(copy.data()+word(bytes+8));
            NestedMap broken{{start,word(bytes+12)},{}};
            broken.trace.insert(broken.map);
            for (int pass=0; pass<2; ++pass) {
                LookupPath251 candidate(broken.trace);
                auto count=searches;
                try {
                    findOffset251(broken,{&corrupt},candidate,u"com.sun.star.awt.XWindow");
                    assert(false);
                } catch (FileFormatException const&) {}
                assert(searches-count==(pass ? 0 : 4));
            }
        }
        if (full==u"com.sun.star") {
            MappedFile isolated{bytes,file.size};
            for (auto query: {u"com.sun.star.awt",u"com.sun.star.uno"}) {
                OUString id(query);
                LookupPath251 first(top.trace), second(top.trace);
                auto initial=findOffset251(top,{&isolated},first,id);
                auto count=searches;
                assert(findOffset251(top,{&isolated},second,id)==initial);
                assert(count==searches);
                if (!initial) ++negativeHits;
            }
            // An awt hash collision, an embedded NUL and near misses.
            assert(!file.child251(u"a\u00b7t"));
            assert(!file.child251(std::u16string_view(u"fram\0",5)));
            assert(!file.child251(u"fram"));
            assert(!file.child251(u"frames"));
            LookupPath251 other(top.trace);
            assert(!findOffset251(top,{&isolated},other,u"com.sun.star.a\u00b7t.XWindow"));
        }
#endif
        auto missing=full;
        missing+=u".NoSuchEntry251";
        check(missing,0);
#endif
        if (bytes[data] == 0) {
            ++modules;
            visit(file, data+5, word(bytes+data+1), path, root, full);
            continue;
        }
        ++leaves;
        auto start = allocations;
        auto old = root;
        for (size_t i=1; i<path.size(); ++i) assert(old.insert(path[i]).second);
        auto copy = old;
        assert(copy.size() == path.size());
        before += allocations - start;
        start = allocations;
        LookupPath251 current(root);
        for (size_t i=1; i<path.size(); ++i) assert(current.enter(path[i]));
        after += allocations - start;
        auto owned = current.materialize();
        assert(owned.size() == copy.size());
        for (auto m: copy) assert(owned.count(m));
    }
    path.pop_back();
}
} // anonymous namespace
int main(int argc, char** argv) {
#ifdef PACKED251
    {
        MapEntry entry{};
        MappedFile partial{"name",4};
        assert(compare({&partial},u".nameX",1,5,&entry)==COMPARE_GREATER);
        assert(compare({&partial},u".nam",1,3,&entry)==COMPARE_LESS);
        try { compare({&partial},u"name",0,4,&entry); assert(false); }
        catch(FileFormatException const&) {}
        MappedFile empty{"",0};
        try { compare({&empty},u"",0,0,&entry); assert(false); }
        catch(FileFormatException const&) {}
        MappedFile valid{"name",5};
        assert(compare({&valid},u".name.",1,4,&entry)==COMPARE_EQUAL);
        assert(compare({&valid},std::u16string_view(u"name\0",5),0,5,&entry)==COMPARE_GREATER);
        assert(compare({&valid},u"na\u0100",0,3,&entry)==COMPARE_GREATER);
    }
    // Exercise both encoding limits with an isolated child directory. The
    // same cached word must handle an exact module query and a descent.
    for (unsigned off : {2097151u,2097152u})
    for (unsigned n : {0u,1023u,1024u})
    for (int kind : {0,7}) {
        std::vector<unsigned char> bytes(off+5+8*n);
        auto put = [&](size_t pos,unsigned value){
            for(unsigned i=0;i<4;i++) bytes.at(pos+i)=value>>(8*i);
        };
        unsigned entry=0;
        unsigned pos=80;
        for (auto text:{"com","sun","star","awt"}) {
            put(entry,pos);
            for (auto p=text;*p;++p) bytes[pos++]=*p;
            ++pos;
            unsigned dst=entry==39 ? off : entry+8;
            put(entry+4,dst);
            put(dst+1,1);
            entry=dst+5;
        }
        bytes[off]=kind;
        put(off+1,n);
        for(unsigned i=0;i<n;++i) {
            put(off+5+8*i,80);
            put(off+9+8*i,60);
        }
        MappedFile file{bytes.data(),bytes.size()};
        NestedMap top{{reinterpret_cast<MapEntry const*>(bytes.data()),1},{}};
        top.trace.insert(top.map);
        for(int pass=0;pass<2;pass++) {
            LookupPath251 candidate(top.trace);
            auto before=headers;
            assert(findOffset251(top,{&file},candidate,u"com.sun.star.awt.com")==
                   (kind==0 && n ? 60u:0u));
            bool packed=kind==0 && off<2097152 && n<1024;
            assert(headers-before==(pass ? (packed ? 0:1):4));
            LookupPath251 exact(top.trace);
            assert(findOffset251(top,{&file},exact,u"com.sun.star.awt")==off);
            if(packed) {
                auto cyclic=top;
                cyclic.trace.insert({reinterpret_cast<MapEntry const*>(bytes.data()+off+5),n});
                LookupPath251 retry(cyclic.trace);
                try {
                    findOffset251(cyclic,{&file},retry,u"com.sun.star.awt.com");
                    assert(false);
                } catch(FileFormatException const&) {}
            }
        }
    }
#endif
    MapEntry storage[42]{};
    std::set<Map> root{{storage,1}}, owned;
    {
        LookupPath251 path(root);
        assert(!path.enter({storage,1}));
        assert(path.enter({storage,2}));
        for (int i=1; i<=40; ++i) assert(path.enter({storage+i,1}));
        for (int i=1; i<=40; ++i) assert(!path.enter({storage+i,1}));
        owned = path.materialize();
    }
    assert(owned.size()==42);
    LookupPath251 cursor(owned);
    for (auto m: owned) assert(!cursor.enter(m));
    MappedFile bad{"x",2};
    try { findInMap({&bad}, storage, 1, u"x", 0, 1); assert(false); }
    catch (FileFormatException const&) {}
    storage[0].name.b[0]=2;
    try { findInMap({&bad}, storage, 1, u"x", 0, 1); assert(false); }
    catch (FileFormatException const&) {}
#ifdef PREFIX251
    // A corrupt first path must never publish or poison the next lookup.
    unsigned char broken[32]{};
    broken[0]=8; broken[4]=16;
    broken[8]='c'; broken[9]='o'; broken[10]='m';
    broken[17]=255;
    MappedFile truncated{broken,sizeof broken};
    NestedMap top{{reinterpret_cast<MapEntry const*>(broken),1},{}};
    top.trace.insert(top.map);
    for (int attempt=0; attempt<2; ++attempt) {
        LookupPath251 path(top.trace);
        try {
            findOffset251(top,{&truncated},path,u"com.sun.star.X");
            assert(false);
        } catch (FileFormatException const&) {}
        assert(!truncated.ready251.load());
    }
#endif
    for (int i=1; i<argc; ++i) {
        std::ifstream f(argv[i], std::ios::binary);
        std::vector<unsigned char> b(std::istreambuf_iterator<char>(f), {});
        assert(b.size() >= 16);
        std::vector<Map> path;
        std::set<Map> databaseRoot;
        visit({b.data(),b.size()}, word(b.data()+8), word(b.data()+12), path, databaseRoot);
    }
    std::cout << leaves << " leaves, " << modules << " modules, path allocations "
              << before << " -> " << after << std::endl;
    assert(leaves && modules && before && !after);
#ifdef PREFIX251
    assert(saved);
#ifdef CHILDREN251
    assert(childHits && negativeHits);
    std::cout << "warm map headers " << warmHeaders << std::endl;
    std::cout << "child directory hits " << childHits
              << ", repeated negative provider checks " << negativeHits << std::endl;
#else
    assert(!childHits);
#endif
    std::cout << "directory searches avoided including misses " << saved << std::endl;
#endif
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'probe'
    subprocess.run(['c++', '-std=c++20', '-O0', *(['-DPACKED251'] if packed else []), *(['-DCHILDREN251'] if children else []), *(['-DPREFIX251'] if prefix else []), '-x', 'c++', '-', '-o', binary],
                   input=probe, text=True, check=True)
    subprocess.run([binary, program/'types.rdb', program/'types/offapi.rdb',
                    program/'types/oovbaapi.rdb'], check=True)
