"""Exercise the generated read loops, truncate policy and Calc chunk boundaries."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

code = runpy.run_path(str(Path(__file__).resolve().parents[1]/'payload-storage.py'))
root = Path(sys.argv[1])


def apply(name, fn):
    return code[fn]((root/code[name]).read_text())


def part(s, start, end):
    a = s.index(start)
    return s[a:s.index(end, a)]


memory = apply('memory', 'stream')
binary = apply('binary', 'object_read')
fonts = apply('fonts', 'font')
sort = apply('sort', 'sort_limit')
assert 'maData.reserve' not in memory and 'fontData.reserve' not in fonts
assert fonts.index('sufficientTTFRights(font,') < fonts.index('fileUrl = writeFontBytesToFile(fontData')
stub = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <vector>
using sal_Int8 = signed char;
using sal_Int32 = int;
using sal_uInt64 = uint64_t;
using SCCOL = int;
using SCROW = int;
#define SAL_CALL
constexpr const char16_t* operator""_ustr(const char16_t* p, size_t) { return p; }
namespace io { struct IOException { const char16_t* msg; }; }
namespace uno {
template<class T> struct Sequence : std::vector<T> {
    int getLength() const { return this->size(); }
    const T* getConstArray() const { return this->data(); }
};
}
auto asNonConstRange(uno::Sequence<sal_Int8>& s) { return s.data(); }
struct Input {
    std::vector<sal_Int8> bytes;
    size_t pos = 0;
    int limit, step, fault=0;
    Input* getDocumentStream() { return this; }
    int readBytes(uno::Sequence<sal_Int8>& dest, int requested) {
        assert(requested==limit);
        int n = std::min({requested, step, int(bytes.size()-pos)});
        dest.assign(bytes.begin()+pos, bytes.begin()+pos+n);
        pos += n;
        return fault ? fault : n;
    }
    int readSomeBytes(uno::Sequence<sal_Int8>& dest, int n) { return readBytes(dest,n); }
};
struct Object {
    Input* mpStream;
    bool mbRead = false;
    std::vector<sal_Int8> mSequence;
    void read() {
        BINARY
    }
};
bool font(Input* stream, const std::vector<unsigned char>& key, std::vector<char>& result) {
    FONT
    result.swap(fontData);
    return true;
}
struct Memory {
    std::vector<sal_Int8> maData;
    int mnCursor;
    void truncate() {
        TRUNCATE
    }
};
struct ScSortInfoArray { struct Cell { char data[100]; }; };
SORT
int main() {
    for (int n : {0,1,4096,8191,8192,8193,3145729}) {
        Input input{{},0,8192,337};
        for (int i=0;i<n;i++) input.bytes.push_back(sal_Int8(i));
        Object document{&input};
        document.read();
        assert(document.mbRead && document.mSequence==input.bytes);
        input.pos=0;
        input.limit=4096;
        std::vector<unsigned char> key(4500,0x45);
        std::vector<char> decoded;
        assert(font(&input,key,decoded) && decoded.size()==input.bytes.size());
        for (int i=0;i<n;i++)
            assert(decoded[i]==char(input.bytes[i]^(i<4500?0x45:0)));
    }
    for (int fault : {-1,2,8193}) {
        Input input{{42},0,8192,1,fault};
        Object document{&input};
        try { document.read(); assert(false); } catch(const io::IOException&) {}
        assert(!document.mbRead && document.mSequence.empty());
        input.limit=4096;
        std::vector<char> result;
        assert(!font(&input,{},result));
    }
    for (int n : {0,32,8192,8193,1048576}) {
        Memory m;
        m.maData.resize(n);
        m.mnCursor=n;
        m.truncate();
        assert(!m.mnCursor && m.maData.empty() && m.maData.capacity()<=8192);
    }
    for (int extent : {1,2,512,2621,2622,16384,1048576}) {
        int nRow1=1,nLastRow=extent,nCol1=1,nLastCol=extent;
        COLS
        ROWS
        assert(nChunkRows==nChunkCols && nChunkCols>=1);
        assert(nChunkCols==1 || nChunkCols*extent*sizeof(ScSortInfoArray::Cell)<=262144);
        int visited=0;
        for (int i=0;i<16384;i+=nChunkCols)
            visited+=std::min(nChunkCols,16384-i);
        assert(visited==16384);
    }
}
'''
snippets = {
    'BINARY': part(binary,'    constexpr sal_Int32 chunk', '\n}'),
    'FONT': part(fonts, '        size_t keyPos = 0;', '#if ENABLE_EOT'),
    'TRUNCATE': part(memory,'    // Retain at most', '\n}'),
    'SORT': part(sort,'constexpr sal_Int32 kSortCellsChunk', '\n'),
    'COLS': part(sort,'const SCCOL nChunkCols =', '\n'),
    'ROWS': part(sort,'const SCROW nChunkRows =', '\n'),
}
for key, value in snippets.items():
    stub = stub.replace(key, value)
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp)/'test.cxx'
    src.write_text(stub)
    subprocess.run(['c++','-O2','-std=c++20',src,'-o',src.with_suffix('')],check=True)
    subprocess.run([src.with_suffix('')],check=True)
    print('Object and font reads, invalid counts, truncation and sort spans passed')
