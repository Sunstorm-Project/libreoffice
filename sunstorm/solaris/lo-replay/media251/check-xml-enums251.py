# SPDX-License-Identifier: MPL-2.0
"""Compare the pinned header with its SPARC overlay on the host."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

maps = runpy.run_path(str(Path(__file__).with_name('xml-enums251.py')))
source = Path(sys.argv[1])
original = (source/'include'/maps['header']).read_text()
candidate = maps['edit'](original)
for data in (candidate, original.replace(' EnumT nValue_', ' int nValue_', 1),
             original.replace(' nNameLength_', ' size_', 1)):
    try:
        maps['edit'](data)
    except ValueError:
        continue
    raise ValueError('constructor change went undetected')

fixture = r'''
#include <cassert>
#include <string_view>
#include <type_traits>
#include <sal/types.h>
namespace xmloff::token { enum XMLTokenEnum : sal_Int16 { None, Left, Right }; }
namespace before {
#include "before.hxx"
}
#undef INCLUDED_XMLOFF_XMLEMENT_HXX
namespace after {
#include "after.hxx"
}
using namespace xmloff::token;
enum class Alignment : sal_Int16 { Auto = -1, End = 3 };
enum Kind { Sender = 9, Next = 65535 };
template<class T> void compare(XMLTokenEnum token, T value)
{
    using A = before::SvXMLEnumMapEntry<T>;
    using B = after::SvXMLEnumMapEntry<T>;
    static_assert(sizeof(A)==sizeof(B) && sizeof(B)==4 && alignof(A)==alignof(B));
    static_assert(std::is_trivially_copyable_v<B>);
    const A a(token,value);
    const B b(token,value);
    assert(a.GetToken()==b.GetToken() && b.GetToken()==token);
    assert(a.GetValue()==b.GetValue() && b.GetValue()==static_cast<sal_uInt16>(value));
}
int main()
{
    constinit static const after::SvXMLEnumMapEntry<Alignment> a[] = {
        {Left, Alignment::Auto}, {Right, Alignment::End}, {None, Alignment::Auto}
    };
    assert(a[0].GetValue()==65535 && a[1].GetValue()==3 && a[2].GetToken()==None);
    using O = before::SvXMLEnumStringMapEntry<Kind>;
    using N = after::SvXMLEnumStringMapEntry<Kind>;
    static_assert(sizeof(O)==sizeof(N) && alignof(O)==alignof(N));
    const O old[] = { ENUM_STRING_MAP_ENTRY("Sender",Sender),
                      ENUM_STRING_MAP_ENTRY("Next",Next), {nullptr,0,Sender} };
    constinit static const N rows[] = { ENUM_STRING_MAP_ENTRY("Sender",Sender),
                                        ENUM_STRING_MAP_ENTRY("Next",Next), {nullptr,0,Sender} };
    for (int i=0;i<3;++i) {
        assert(old[i].GetValue()==rows[i].GetValue());
        assert(old[i].GetNameLength()==rows[i].GetNameLength());
        if (i<2)
            assert(std::string_view(old[i].GetName())==rows[i].GetName());
        else
            assert(!old[i].GetName() && !rows[i].GetName());
    }
    for (int i=0;i<65536;++i) {
        auto token=static_cast<XMLTokenEnum>(static_cast<sal_Int16>(65535-i));
        compare(token,static_cast<sal_Int16>(i));
        compare(token,static_cast<sal_uInt16>(i));
    }
    compare(Left,true);
    compare(Right,false);
    compare(None,Alignment::Auto);
    compare(Right,Alignment::End);
    compare(None,static_cast<sal_Int32>(0x123456));
}
'''
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'sal').mkdir()
    (root/'sal/types.h').write_text('#pragma once\n#include <cstdint>\n'
        'using sal_Int16=int16_t; using sal_uInt16=uint16_t; using sal_Int32=int32_t;\n')
    (root/'before.hxx').write_text(original)
    (root/'after.hxx').write_text(candidate)
    (root/'test.cxx').write_text(fixture)
    subprocess.run(['c++','-std=c++20','-I.', '-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    'test.cxx','-o','compare'],cwd=root,check=True)
    subprocess.run([root/'compare'],cwd=root,check=True)
print('Signed and unsigned 16-bit values, tags, booleans, names and sentinels matched')
