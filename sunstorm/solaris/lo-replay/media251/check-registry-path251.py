"""Exercise generated provider lookup code on trusted staged UNOIDL databases."""
from pathlib import Path
import subprocess
import sys
import tempfile

reader = Path(sys.argv[1]).read_text()
program = Path(sys.argv[2])
code = reader[reader.index("struct MapEntry {"):reader.index("std::vector< OUString > readAnnotations(")]
probe = r'''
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
using OUString = std::u16string;
struct MappedFile { void const* address; uint64_t size; int uri = 0; };
namespace rtl {
template<class T> struct Reference {
    T const* p;
    bool is() const { return p != nullptr; }
    T const* operator->() const { return p; }
};
}
auto operator""_ustr(char16_t const* s, size_t) { return s; }
struct FileFormatException { FileFormatException(int, char16_t const*) {} };
uint32_t word(unsigned char const* b) {
    return b[0] | b[1]<<8 | b[2]<<16 | uint32_t(b[3])<<24;
}
struct Memory32 {
    unsigned char b[4];
    uint32_t getUnsigned32() const { return word(b); }
};
struct Map { struct MapEntry const* begin; uint32_t size; };
''' + code + r'''
size_t leaves, modules, before, after;
void visit(MappedFile const& file, uint32_t pos, uint32_t count,
           std::vector<Map>& path, std::set<Map>& root) {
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
        if (bytes[data] == 0) {
            ++modules;
            visit(file, data+5, word(bytes+data+1), path, root);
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
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'probe'
    subprocess.run(['c++', '-std=c++20', '-O0', '-x', 'c++', '-', '-o', binary],
                   input=probe, text=True, check=True)
    subprocess.run([binary, program/'types.rdb', program/'types/offapi.rdb',
                    program/'types/oovbaapi.rdb'], check=True)
