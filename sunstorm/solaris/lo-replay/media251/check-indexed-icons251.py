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
#include <map>
#include <zlib.h>
#include "icon-index251.hxx"
using sal_Int8 = signed char;
using sal_uInt32 = unsigned;
using sal_uInt64 = unsigned long long;
struct OUString : std::string {
    using std::string::string;
    OUString(const std::string& s):std::string(s){}
    bool endsWith(const char* s) const { return ends_with(s); }
    static OUString fromUtf8(std::string_view s) { return OUString(std::string(s)); }
    int getLength() const { return int(size()); }
    const char* getStr() const { return c_str(); }
};
int stripped=0;
OUString getNameNoExtension(std::string_view s) {
    ++stripped;
    return OUString::fromUtf8(s.substr(0,s.rfind('.')));
}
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
    std::map<OUString,OUString> links;
    assert(!indexedSvgLinks251);
    OUString name;
    std::string_view entry;
    while(std::getline(std::cin,name)) {
        if(name.at(0)=='-') {
            char kind=name.at(1);
            name.erase(0,2);
            assert(lookup251(kind,name).empty());
            continue;
        }
        if(name.at(0)=='L') {
            name.erase(0,1);
            auto alias=lookup251('L',name);
            assert(!alias.empty());
            if(name.endsWith(".png")) {
                int prior=stripped;
                auto& link=indexedLink251(links,name);
                assert(link==alias && &indexedLink251(links,name)==&link && stripped==prior);
                OUString vectorName=name.substr(0,name.size()-4)+".svg";
                assert(&indexedLink251(links,vectorName)==&link);
            }
            std::cout.write(alias.data(),alias.size());
            std::cout.put('\n');
            continue;
        }
        assert(name.at(0)=='I');
        name.erase(0,1);
        OUString absent(name.c_str());
        absent += ".svg";
        assert(lookup251('I',absent).empty());
        absent = OUString("invalid-locale/");
        absent += name;
        assert(lookup251('I',absent).empty());
        entry=lookup251('I',name);
        auto data=index.readEntry(entry);
        std::cout.write(reinterpret_cast<const char*>(data.getConstArray()),data.size());
    }
    auto prior=links.size();
    OUString missing("cmd/sc_missing-icon-251.png");
    assert(&indexedLink251(links,missing)==&missing && prior==links.size());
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
    aliases = {}
    def large(name):
        folder, slash, leaf = name.rpartition(b'/')
        if slash and leaf.startswith(b'lc_'):
            return folder+b'/32/'+leaf[3:]
    for row in z.read('links.txt').splitlines():
        if row and not row.startswith(b'#'):
            key, target = row.split()
            aliases[key] = target
            if large(key) and large(target):
                aliases[large(key)] = large(target)
    requests = [b'L'+key for key in aliases]+[b'I'+n.encode() for n in names]
    # Probe derived missing sizes, partial prefixes and locale boundaries.
    absent=set()
    prefixes=[b'cmd/sc_',b'cmd/lc_',b'cmd/32/',b'cmd/',b'cmd/xx/sc_']
    for kind,keys in ((b'I',{n.encode() for n in names}),(b'L',set(aliases))):
        for key in keys|{b'cmd/lc_.png',b'cmd/sc_'}:
            for prefix in prefixes[:3]:
                if key.startswith(prefix):
                    for other in prefixes:
                        candidate=other+key[len(prefix):]
                        if candidate not in keys:
                            absent.add(b'-'+kind+candidate)
    assert absent
    requests.extend(sorted(absent))
    result = subprocess.run(['./check',archive],cwd=tmp,input=b'\n'.join(requests)+b'\n',
                            stdout=subprocess.PIPE,check=True)
    payload = b''.join(z.read(n) for n in names)
    assert result.stdout == b''.join(target+b'\n' for target in aliases.values()) + payload
    print(len(aliases), 'aliases and', 2*len(names)+len(absent), 'missing requests passed')
    print(len(names), 'PNGs,', len(payload), 'bytes and six error cases passed')

# The narrow length field must never silently wrap or produce a partial header.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'oversized.zip'
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('cmd/sc_oversized.png',bytes(65536))
        z.writestr('links.txt',b'')
    fail=subprocess.run([sys.executable,'-IB',here/'icon-index251.py',path],
                        cwd=tmp,stderr=subprocess.PIPE)
    assert fail.returncode and b'review compact Colibre record' in fail.stderr
    assert not (Path(tmp)/'icon-index251.hxx').exists()
