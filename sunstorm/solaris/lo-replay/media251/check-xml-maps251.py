"""Exercise actual mapper bodies with small host stand-ins for UNO and the factory."""
from pathlib import Path
import runpy
import subprocess
import tempfile

mod = runpy.run_path(str(Path(__file__).with_name('xml-maps251.py')))
unit = 'xmloff/source/style/xmlprmap'
original = (Path('/src')/(unit+'.cxx')).read_text()
header = Path('/src/include/xmloff/xmlprmap.hxx').read_text()
decl = header[header.index('    XMLPropertySetMapper(\n'):header.index('    bool exportXML(')]
decl = decl.replace(' override;', ';')
prefix = r'''
#include <cassert>
#include <cstdint>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <vector>
#include <thread>
#include <iostream>
using sal_Int32=int32_t;
using sal_uInt32=uint32_t;
using sal_Int16=int16_t;
using sal_uInt16=uint16_t;
using OUString=std::u16string;
namespace rtl { template<class T> using Reference=std::shared_ptr<T>; }
namespace o3tl { unsigned make_unsigned(int n) {return unsigned(n);} }
namespace SvtSaveOptions { using ODFSaneDefaultVersion=int; }
namespace xmloff::token {
using XMLTokenEnum=short;
const OUString& GetXMLToken(int n) {
    static const OUString names[]={u"",u"alpha",u"beta"};
    return names[n];
}
bool IsXMLToken(std::u16string_view s, int n) {return s==GetXMLToken(n);}
}
namespace SvXMLImport {
const OUString& getNameFromToken(int n) {return xmloff::token::GetXMLToken(n&65535);}
}
constexpr int NMSP_SHIFT=16, XML_TYPE_PROP_MASK=0xff00, MID_FLAG_MASK=255;
struct XMLPropertyHandler {};
struct XMLPropertyHandlerFactory {
    mutable std::map<int,XMLPropertyHandler> used;
    const XMLPropertyHandler* GetPropertyHandler(int n) const {
        return &used[n];
    }
};
struct XMLPropertyMapEntry {
    short meXMLName;
    int mnType;
    unsigned short mnNameSpace;
    short mnContextId;
    int mnEarliestODFVersionForExport;
    bool mbImportOnly;
    const OUString& getApiName() const {return xmloff::token::GetXMLToken(meXMLName);}
    bool IsEnd() const {return meXMLName==0;}
};
struct XMLPropertySetMapper {
    void RemoveEntry(sal_Int32);
    struct Impl;
    std::unique_ptr<Impl> mpImpl;
'''+decl+r'''
};
'''
test = r'''
int main() {
    XMLPropertyMapEntry data[]={{1,257,2,3,4,false},{2,258,2,4,5,true},
                                {1,259,2,5,6,false},{}};
    auto a=std::make_shared<XMLPropertyHandlerFactory>();
    auto b=std::make_shared<XMLPropertyHandlerFactory>();
    std::weak_ptr<XMLPropertyHandlerFactory> owner=b;
    auto in=std::make_shared<XMLPropertySetMapper>(data,b,false);
    XMLPropertySetMapper out(data,a,true);
    assert(in->GetEntryCount()==3 && out.GetEntryCount()==2);
    assert(in->GetEntryIndex(2,u"beta",256)==1);
    assert(out.GetEntryIndex(2,u"beta",256)==-1);
    assert(out.GetEntryIndex((3<<16)|1,256,0)==1);
    assert(out.GetEntryIndex(2,u"alpha",512)==-1);
    assert(out.GetEntryXMLName(0)==u"alpha" && out.GetEntryContextId(1)==5);
    out.AddMapperEntry(in);
    in.reset(); b.reset();
    assert(!owner.expired() && out.GetEntryCount()==4);
    assert(out.GetEntryContextId(2)==3 && out.GetEntryContextId(3)==5);
    std::cout << a->used.size() << ' ' << owner.lock()->used.size() << '\n';
    auto p=out.GetPropertyHandler(0);
    assert(p && p==out.GetPropertyHandler(0) && p!=out.GetPropertyHandler(2));
    out.RemoveEntry(1);
    assert(out.GetEntryCount()==3 && out.GetEntryContextId(1)==3);
    std::thread x([&]{for(int i=0;i<1000;++i) assert(out.GetPropertyHandler(2));});
    std::thread y([&]{for(int i=0;i<1000;++i) assert(out.GetPropertyHandler(2));});
    x.join(); y.join();
    assert(owner.lock()->used.count(3));
}
'''
with tempfile.TemporaryDirectory() as t:
    for s, expected in [(original,'2 3'),(mod['transform'](unit,original),'0 0')]:
        body = s[s.index('using ::xmloff::token::GetXMLToken;'):s.index('// Export a Property')]
        body += s[s.index('// Search for the given name'):s.index('/** searches for an entry')]
        body += s[s.index('void XMLPropertySetMapper::RemoveEntry'):]
        Path(t,'probe.cxx').write_text(prefix+body+test)
        subprocess.run(['g++','-std=c++20','-O2','-pthread','probe.cxx','-o','probe'],cwd=t,check=True)
        result = subprocess.check_output(['./probe'],cwd=t,text=True).strip()
        print('handler types before first use:',result)
        if result!=expected:
            raise ValueError(expected)
