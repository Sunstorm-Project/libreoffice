"""Check actual dispatch and initialization branches with counted host doubles."""
from pathlib import Path
import subprocess
import tempfile

src = Path(__file__).with_name('xml-operations251.cxx').read_text()
src = src[src.index('struct XmlOperations251'):]
head = r'''
#include <cassert>
#include <string>
#include <vector>
#include <string_view>
using OUString = std::u16string;
using sal_Int8 = signed char;
#define SAL_DLLPUBLIC_EXPORT
#define _ustr
constexpr int SAL_LOADMODULE_NOW=2, SAL_LOADMODULE_GLOBAL=256;
namespace css::uno {
template<class T> using Sequence = std::vector<T>;
struct RuntimeException { explicit RuntimeException(const char16_t*) {} };
}
namespace xmlsecurity {
enum class EqualMode { A, B };
bool EqualDistinguishedNames(std::u16string_view,std::u16string_view,EqualMode);
OUString bigIntegerToNumericString(const css::uno::Sequence<sal_Int8>&);
css::uno::Sequence<sal_Int8> numericStringToBigInteger(std::u16string_view);
}
void initXmlSec();
void deInitXmlSec();
struct XMLDocumentWrapper_XmlSecImpl {};
struct XmlOperations251;
const XmlOperations251* entry();
int mode=0, loads=0, releases=0, closes=0, calls=0;
namespace osl {
struct Module {
    bool held=false;
    bool loadRelative(void(*)(),std::u16string_view path,int flags) {
        assert(path==u"libsstxmlops.so" && flags==258);
        ++loads;
        return held=mode!=0;
    }
    auto getFunctionSymbol(std::string_view symbol) {
        assert(symbol=="sst_xml_operations_v1");
        return mode==1 ? nullptr : entry;
    }
    void release() { held=false; ++releases; }
    ~Module() { if (held) ++closes; }
};
}
'''
tests = r'''
const XmlOperations251* entry() {
    static XmlOperations251 api;
    api = {
        [] { ++calls; },
        [] { ++calls; },
        [](auto a, auto b, auto mode) { ++calls; return a==u"a" && b==u"b" && mode==xmlsecurity::EqualMode::B; },
        [](const auto& seq) { ++calls; assert(seq.size()==2 && seq[1]==-2); return OUString(u"ok"); },
        [](std::u16string_view s) {
            ++calls;
            if (s==u"error") throw 42;
            assert(s==u"test");
            return css::uno::Sequence<sal_Int8>{7};
        },
        [] { ++calls; return new XMLDocumentWrapper_XmlSecImpl; }
    };
    switch (mode) {
        case 2: return nullptr;
        case 3: api.init=nullptr; break;
        case 4: api.shutdown=nullptr; break;
        case 5: api.equal=nullptr; break;
        case 6: api.format=nullptr; break;
        case 7: api.parse=nullptr; break;
        case 8: api.create=nullptr; break;
    }
    return &api;
}
int main() {
    assert(!loads);
    for (;mode<9;++mode) {
        try { initXmlSec(); assert(false); } catch (const css::uno::RuntimeException&) {}
        assert(!calls && !releases);
    }
    assert(closes==8);
    initXmlSec();
    using namespace xmlsecurity;
    assert(EqualDistinguishedNames(u"a",u"b",EqualMode::B));
    assert(!EqualDistinguishedNames(u"b",u"a",EqualMode::B));
    assert(bigIntegerToNumericString({1,-2})==u"ok");
    assert(numericStringToBigInteger(u"test").at(0)==7);
    try { numericStringToBigInteger(u"error"); assert(false); } catch(int e) { assert(e==42); }
    delete createXmlWrapper251();
    deInitXmlSec();
    assert(calls==8 && releases==1 && loads==10 && closes==8);
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'operations'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                   input=head+src.replace('"_ustr','"')+tests, text=True, check=True)
    subprocess.run([exe],check=True)
print('Nine missing-provider cases, retry, all six operations and provider exception passed')
