# SPDX-License-Identifier: MPL-2.0
"""Compare both SotExchange implementations with counted UNO type requests."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
overlay = runpy.run_path(str(here/'exchange-demand251.py'))
source = Path(sys.argv[1])
upstream = (source/overlay['unit']).read_text()
changed = overlay['edit'](upstream)
formats = (source/'include/sot/formats.hxx').read_text()
constants = (source/'include/comphelper/documentconstants.hxx').read_text()


def implementation(text, namespace):
    body = text[text.index('namespace {'):text.index('bool SotExchange::IsInternal(')]
    decl = re.findall(r'^\w+ SotExchange::\w+\([^\n]+\)', body, re.M)
    if len(decl)!=8:
        raise ValueError('review SotExchange interface')
    return ('namespace '+namespace+' {\nstruct SotExchange {\n'+
            ''.join('static '+d.replace('SotExchange::','')+';\n' for d in decl)+
            '};\n'+body+'\n}\n')


names = set(re.findall(r'MIMETYPE_\w+',upstream))
lines = [s for s in constants.splitlines()
         if s.startswith('inline constexpr OUString ') and s.split()[3] in names]
if len(names)!=24 or len(lines)!=len(names):
    raise ValueError('review document constants')
for wrong in (upstream.replace('UnoType<OUString>','UnoType<Other>',1),
              upstream.replace('rFlavor = FormatArray_Impl()', 'rFlavor = other()',1)):
    try:
        overlay['edit'](wrong)
    except ValueError:
        continue
    raise ValueError('accepted changed format contract')

fixture = r'''
#include <cassert>
#include <iostream>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>
using sal_uInt32 = unsigned;
using sal_Int8 = signed char;
using OUString = std::u16string_view;
constexpr OUString operator ""_ustr(const char16_t *s, size_t n) { return {s,n}; }
template<class T> struct Sequence {};
namespace tools {
template<class T> struct DeleteOnDeinit { T item; T* get() { return &item; } };
}
namespace o3tl {
bool starts_with(OUString s,OUString key,OUString* rest) {
    if (!s.starts_with(key)) return false;
    *rest = s.substr(key.size());
    return true;
}
}
namespace css::datatransfer {
struct DataFlavor {
    OUString MimeType, HumanPresentableName;
    int DataType;
    bool operator==(const DataFlavor&) const = default;
};
}
using css::datatransfer::DataFlavor;
unsigned queries = 0;
namespace cppu {
template<class T> struct UnoType {
    static int get() {
        ++queries;
        return std::is_same_v<T,OUString> ? 1 : std::is_const_v<T> ? 2 : 3;
    }
};
}
#define DBG_ASSERT(condition,message) ((void)0)
''' + formats[formats.index('enum class SotClipboardFormatId'):formats.index('#define SOT_FORMAT_SYSTEM_START')] + (
    '\n'.join(lines)+'\n'+implementation(upstream,'before')+implementation(changed,'after')) + r'''
int main() {
    using Old = before::SotExchange;
    using New = after::SotExchange;
    using Id = SotClipboardFormatId;
    assert(Old::RegisterFormatName(u"Text")==Id::STRING && queries==151);
    queries=0;
    assert(New::RegisterFormatName(u"Text")==Id::STRING && queries==0);
    for (unsigned i=0;i<=unsigned(Id::USER_END);++i) {
        const auto id=static_cast<Id>(i);
        queries=0;
        auto name=New::GetFormatName(id);
        auto mime=New::GetFormatMimeType(id);
        assert(!queries);
        assert(name==Old::GetFormatName(id) && mime==Old::GetFormatMimeType(id));
        if (!name.empty()) assert(Old::RegisterFormatName(name)==New::RegisterFormatName(name));
        DataFlavor a{},b{};
        for (int n=0;n<2;++n) {
            assert(Old::GetFormatDataFlavor(id,a));
            assert(New::GetFormatDataFlavor(id,b) && a==b);
        }
        assert(queries==2);
        for (auto suffix:{u"",u";version=7",u"invalid"}) {
            auto value=std::u16string(mime)+suffix;
            assert(Old::GetFormatIdFromMimeType(value)==New::GetFormatIdFromMimeType(value));
            a.MimeType=value;
            assert(Old::GetFormat(a)==New::GetFormat(a));
        }
        assert(queries==2);
    }
    assert(New::GetFormatIdFromMimeType(New::GetFormatMimeType(Id::STARCHARTDOCUMENT_50))
           ==Id::STARCHART_50);
    DataFlavor custom{u"application/x-test",u"試験",98};
    auto id=Old::RegisterFormat(custom);
    assert(id>Id::USER_END && id==New::RegisterFormat(custom));
    assert(New::RegisterFormat(custom)==id && New::RegisterFormatName(u"試験")==id);
    assert(Old::RegisterFormatMimeType(u"text/example")==New::RegisterFormatMimeType(u"text/example"));
    assert(Old::RegisterFormatName(u"second")==New::RegisterFormatName(u"second"));
    DataFlavor got{};
    assert(New::GetFormatDataFlavor(id,got) && got==custom);
    assert(!New::GetFormatDataFlavor(static_cast<Id>(5555),got) && got==DataFlavor{});
    std::cout<<"151 formats, first and repeat, exact and extended MIME, aliases, dynamic and unknown IDs passed\n";
}
'''
with tempfile.TemporaryDirectory() as folder:
    cpp = Path(folder)/'exchange.cxx'
    exe = Path(folder)/'exchange'
    cpp.write_text(fixture)
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    cpp,'-o',exe],check=True)
    subprocess.run([exe],check=True)
