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
    int lastIndexOf(char c) const {return static_cast<int>(rfind(c));}
    operator std::u16string_view() const {
        static thread_local std::u16string temp;
        temp.assign(begin(),end());
        return temp;
    }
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
struct LanguageTag {
    std::vector<OUString> tags;
    const auto& getFallbackStrings(bool) const {return tags;}
};
int pathCount=0;
OUString createPath(const OUString& name, int pos, const OUString& loc) {
    ++pathCount;
    return name.substr(0,pos+1)+loc+name.substr(pos);
}
LOOKUP
using sal_Int32 = int;
struct IndexedIcons251 {
    bool enabled=true;
    IndexedIcons251* get() {return enabled ? this : nullptr;}
    IndexedIcons251& getCurrentIconSet() {return *this;}
    IndexedIcons251& maNameAccess=*this;
    std::map<OUString,OUString> links;
    const OUString& getRealImageName(const OUString& name) {
        return indexedLink251(links,name);
    }
    std::vector<OUString> getPaths(OUString const& name, LanguageTag const& rLanguageTag) {
        GENERATED_PATHS
    }
};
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
    IndexedIcons251 tree;
    assert(possibleLocale251(u"") && possibleLocale251(u"foo/bar") &&
           possibleLocale251(u"xy.z") && possibleLocale251(u"\u00e9"));
    if(std::string_view(argv[1]).ends_with("images_colibre.zip")) {
        LanguageTag english{{"en-US","en"}};
        auto paths=tree.getPaths("cmd/sc_missing-icon-251.png",english);
        assert(paths.size()==1 && paths[0]=="cmd/sc_missing-icon-251.png");
        tree.enabled=false;
        paths=tree.getPaths("cmd/sc_missing-icon-251.png",english);
        assert(paths.size()==6 && paths[0]=="cmd/en-US/sc_missing-icon-251.png" &&
               paths[3]=="cmd/en/sc_missing-icon-251.svg" &&
               paths[5]=="cmd/sc_missing-icon-251.svg");
        tree.enabled=true;
    }
    // A localized hit must stop before even constructing the next candidate.
    if(std::string_view(argv[1]).ends_with("sparse.zip")) {
        pathCount=0;
        LanguageTag tags{{"ko","ko"}};
        auto hit=match251("cmd/sc_1.png",tags);
        assert(pathCount==1 && hit.path=="cmd/ko/sc_1.png" && !hit.entry.empty());
        auto base=canonical251("cmd/sc_alias.svg");
        assert(base=="cmd/sc_7.png" && match251("cmd/sc_alias.svg",tags,&base).path==base);
        assert(tree.links.empty());
        struct Request { int mnScalePercentage; bool mbLocalized; int mrBitmap; };
        std::map<int,std::map<OUString,std::pair<bool,int>>> scales;
        Request req{100,true,0};
        assert(!cached251(scales,req,base) && scales.empty());
        scales[100][base]={false,17};
        assert(!cached251(scales,req,base) && req.mrBitmap==0);
        req.mbLocalized=false;
        assert(cached251(scales,req,base) && req.mrBitmap==17);
        assert(!cached251(scales,req,OUString("absent")) && scales[100].size()==1);
        scales[200][base]={true,27};
        req={200,false,9};
        assert(!cached251(scales,req,base) && req.mrBitmap==9);
        req.mbLocalized=true;
        assert(cached251(scales,req,base) && req.mrBitmap==27);
        req.mnScalePercentage=150;
        assert(!cached251(scales,req,base) && scales.size()==2 && req.mrBitmap==27);
        req={100,false,0};
        assert(cached251(scales,req,base) && req.mrBitmap==17);
    }
    auto compare=[&](const OUString& name,const LanguageTag& tags) {
        auto hit=match251(name,tags);
        auto base=canonical251(name);
        auto cached=match251(name,tags,&base);
        assert(hit.path==cached.path && hit.entry==cached.entry);
        for(const auto& path:tree.getPaths(name,tags)) {
            auto entry=lookup251('I',path);
            if(entry.empty()) continue;
            assert(hit.path==path && hit.entry==entry);
            return;
        }
        assert(hit.entry.empty());
    };
    OUString name;
    std::string_view entry;
    while(std::getline(std::cin,name)) {
        if(name.at(0)=='?') {
            auto pos=name.find('/');
            OUString loc=name.substr(1,pos-1);
            compare(name.substr(pos+1),{{loc}});
            auto paths=tree.getPaths(name.substr(pos+1),{{loc}});
            assert(paths.size()==2);
            std::cout<<paths.front()<<'\n';
            continue;
        }
        if(name.at(0)=='-') {
            char kind=name.at(1);
            name.erase(0,2);
            compare(name,{});
            assert(lookup251(kind,name).empty());
            continue;
        }
        if(name.at(0)=='L') {
            name.erase(0,1);
            compare(name,{});
            auto ref=lookup251('L',name);
            assert(ref.size()==2);
            auto alias=alias251(ref);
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
        compare(name,{});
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
def exercise(archive):
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
        run(tmp,z,archive)


def run(tmp,z,archive):
    subprocess.run([sys.executable, here/'icon-index251.py',archive],cwd=tmp,check=True)
    source=Path(tmp)/'vcl/source/image/ImplImageTree.cxx'
    source.parent.mkdir(parents=True)
    if len(sys.argv)>2:
        source.write_bytes((Path(sys.argv[2])/'vcl/source/image/ImplImageTree.cxx').read_bytes())
    else:
        source.write_bytes(subprocess.check_output(
            ['git','show','HEAD:vcl/source/image/ImplImageTree.cxx'],cwd=here))
    subprocess.run([sys.executable,'-IB',here/'indexed-icons251.py','--source-only',tmp],
                   cwd=tmp,check=True)
    generated=(Path(tmp)/'ImplImageTree251.cxx').read_text()
    assert generated.count('match251(')==3
    assert 'return makeUrl(hit.path);' in generated
    assert generated.count('direct->readEntry(hit.entry)')==2
    assert 'auto key = direct ? resolved :' in generated
    paths=generated[generated.index('    std::vector<OUString> sPaths;'):
                    generated.index('    return sPaths;')+len('    return sPaths;')]
    program = '#include <iostream>\n'+fixture.replace('LOOKUP',lookup).replace('READER',reader).replace('GENERATED_PATHS',paths)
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
    localized=[]
    for key in sorted(set(aliases)|{n.encode() for n in names}):
        parts=key.rsplit(b'/',2)
        if len(parts)==3 and all(parts) and key.endswith(b'.png'):
            folder,locale,leaf=parts
            requests.append(b'?'+locale+b'/'+folder+b'/'+leaf)
            localized.append(aliases.get(key,key)+b'\n')
    result = subprocess.run(['./check',archive],cwd=tmp,input=b'\n'.join(requests)+b'\n',
                            stdout=subprocess.PIPE,check=True)
    payload = b''.join(z.read(n) for n in names)
    assert result.stdout == b''.join(target+b'\n' for target in aliases.values()) + payload + b''.join(localized)
    print(len(localized),'directory and alias candidates passed')
    print(len(aliases), 'aliases and', 2*len(names)+len(absent), 'missing requests passed')
    print(len(names), 'PNGs,', len(payload), 'bytes and six error cases passed')

exercise(archive)

# Exercise every nonempty size mask in two buckets with other sizes
# missing before and after it. Include a common link, localized directories,
# shared targets, and a one-size-only alias that must not match other sizes.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'sparse.zip'
    with zipfile.ZipFile(path,'w') as z:
        for mask in range(1,8):
            for i,prefix in enumerate(('cmd/sc_', 'cmd/lc_', 'cmd/32/')):
                if mask & (1<<i):
                    z.writestr(prefix+str(mask)+'.png',bytes([mask,i]))
        z.writestr('cmd/ko/sc_1.png',b'localized')
        z.writestr('cmd/1.png',b'plain')
        z.writestr('links.txt',b'plain.png other/missing.png\n'
                   b'long.png cmd/32/'+b'a'*244+b'.png\n'
                   b'other.png cmd/lc_1.png\n'
                   b'cmd/sc_alias.png cmd/sc_7.png\n'
                   b'cmd/lc_alias.png cmd/lc_7.png\ncmd/sc_more.png cmd/sc_7.png\n')
    exercise(path)

# A valid ZIP can exceed the new 16-bit payload directory. Reject it
# before publishing any header even when all individual entries fit.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'too-many.zip'
    with zipfile.ZipFile(path,'w') as z:
        for i in range(65535//9+1):
            z.writestr(f'cmd/sc_{i}.png',b'x')
        z.writestr('links.txt',b'')
    fail=subprocess.run([sys.executable,'-IB',here/'icon-index251.py',path],
                        cwd=tmp,stderr=subprocess.PIPE)
    assert fail.returncode and b'icon directory exceeds index limits' in fail.stderr
    assert not (Path(tmp)/'icon-index251.hxx').exists()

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

# The two size bits must never alias the beginning of the target pool.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'alias-overflow.zip'
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('links.txt',b''.join(b'x%d.png '%i+b'a'*200+b'%d.png\n'%i for i in range(100)))
    fail=subprocess.run([sys.executable,'-IB',here/'icon-index251.py',path],
                        cwd=tmp,stderr=subprocess.PIPE)
    assert fail.returncode and b'review packed icon alias offsets' in fail.stderr
    assert not (Path(tmp)/'icon-index251.hxx').exists()
