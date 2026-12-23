# SPDX-License-Identifier: MPL-2.0
"""Resolve the UNO type only when a complete clipboard flavor is requested."""
from pathlib import Path

unit = Path('sot/source/base/exchange.cxx')
types = (('Bytes','cppu::UnoType<Sequence<sal_Int8>>::get()',144),
         ('Text','cppu::UnoType<OUString>::get()',6),
         ('Math','::cppu::UnoType<const Sequence< sal_Int8 >>::get()',1))


def edit(s):
    start = s.index('const DataFlavor* FormatArray_Impl()')
    stop = s.index('    static_assert(std::size(aInstance)',start)
    rows = s[s.index('    {',start):stop]
    for tag,expr,count in types:
        if rows.count(expr) != count:
            raise ValueError('review clipboard type '+tag)
        rows = rows.replace(expr,'Transfer251::'+tag)
    if rows.count('Transfer251::') != 151 or '::get()' in rows:
        raise ValueError('review clipboard directory')
    s = s[:start]+'''enum class Transfer251 : unsigned char { Bytes, Text, Math };
struct Format251
{
    OUString MimeType;
    OUString HumanPresentableName;
    Transfer251 kind;
};

const Format251* FormatArray_Impl()
{
    static constexpr Format251 aInstance[] =
'''+rows+s[stop:]
    cases = ''.join('            case Transfer251::'+tag+': rFlavor.DataType = '+expr+'; break;\n'
                    for tag,expr,_ in types)
    for old,new,count in (
        ('const DataFlavor* pFormatArray_Impl', 'const Format251* pFormatArray_Impl', 2),
        ('        rFlavor = FormatArray_Impl()[static_cast<int>(nFormat)];',
         '''        const auto& entry = FormatArray_Impl()[static_cast<int>(nFormat)];
        rFlavor.MimeType = entry.MimeType;
        rFlavor.HumanPresentableName = entry.HumanPresentableName;
        switch (entry.kind)
        {
'''+cases+'''        }''', 1),
        ('    DataFlavor  aFlavor;','''    if (nFormat <= SotClipboardFormatId::USER_END)
        return FormatArray_Impl()[static_cast<int>(nFormat)].HumanPresentableName;
    DataFlavor  aFlavor;''', 1)):
        if s.count(old)!=count:
            raise ValueError('review clipboard access '+old)
        s = s.replace(old,new)
    return s


def apply(src,out):
    dest = out/unit
    dest.parent.mkdir(parents=True,exist_ok=True)
    value = edit((src/unit).read_text())
    with dest.open('x') as stream:
        stream.write(value)
