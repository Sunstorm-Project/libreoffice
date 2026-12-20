"""Run the indexed C++ lookup and payload reader against an installed Colibre ZIP."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
archive = Path(sys.argv[1]).resolve()
src = (here/'indexed-icons251.inc').read_text()
lookup = src[src.index('std::string_view lookup251'):src.index('class IndexedIcons251')]
reader = src[src.index('    uno::Sequence<sal_Int8> readEntry'):src.index('    uno::Any SAL_CALL getByName')]
fixture = r'''
#include <cassert>
#include <cstring>
#include <fstream>
#include <string>
#include <string_view>
#include <vector>
#include <mutex>
#include <zlib.h>
#include "icon-index251.hxx"
using sal_Int8 = signed char;
using sal_uInt32 = unsigned;
using sal_uInt64 = unsigned long long;
struct OUString : std::string {
    using std::string::string;
    int getLength() const { return int(size()); }
    const char* getStr() const { return c_str(); }
};
using OString = OUString;
#define OUStringToOString(key, enc) key
unsigned rtl_crc32(unsigned initial, const void* p, unsigned n) {
    return crc32(initial, static_cast<const Bytef*>(p), n);
}
namespace uno {
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    auto getConstArray() const { return this->data(); }
    auto getArray() { return this->data(); }
};
}
namespace container { struct NoSuchElementException {}; }
constexpr int osl_Pos_Absolut = 0;
namespace osl {
struct File {
    static constexpr int E_None = 0;
    std::ifstream data;
    int fault = 0;
    int setPos(int, unsigned off) { data.seekg(off); return fault==1 || !data; }
    int read(sal_Int8* p, unsigned len, sal_uInt64& got) {
        data.read(reinterpret_cast<char*>(p),len);
        got=data.gcount();
        if(fault==3) --got;
        if(fault==4) p[0]^=1;
        return fault==2 || !data;
    }
};
}
LOOKUP
struct Index {
    osl::File file;
    std::mutex lock;
    READER
};
int main(int argc, char** argv) {
    assert(argc==2 && indexedPngOnly251);
    Index index;
    index.file.data.open(argv[1],std::ios::binary);
    OUString name;
    std::string_view entry;
    while(std::getline(std::cin,name)) {
        entry=lookup251('I',name);
        auto data=index.readEntry(entry);
        std::cout.write(reinterpret_cast<const char*>(data.getConstArray()),data.size());
    }
    assert(!entry.empty() && lookup251('I',OUString("missing.png")).empty());
    for(int f=0;f<=5;++f) {
        index.file.fault=f;
        try {
            index.readEntry(f==0 ? entry.substr(1) : f==5 ? std::string_view{} : entry);
            assert(false);
        } catch(container::NoSuchElementException const&) {}
    }
}
'''
with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
    subprocess.run([sys.executable, here/'icon-index251.py',archive],cwd=tmp,check=True)
    program = '#include <iostream>\n'+fixture.replace('LOOKUP',lookup).replace('READER',reader)
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-x','c++','-','-lz','-o','check'],
                   cwd=tmp,input=program.encode(),check=True)
    names = [n for n in z.namelist() if n.endswith('.png')]
    assert names and len(set(names))==len(names)
    result = subprocess.run(['./check',archive],cwd=tmp,input=('\n'.join(names)+'\n').encode(),
                            stdout=subprocess.PIPE,check=True)
    assert result.stdout == b''.join(z.read(n) for n in names)
    print(len(names), 'PNGs,', len(result.stdout), 'bytes and six error cases passed')
