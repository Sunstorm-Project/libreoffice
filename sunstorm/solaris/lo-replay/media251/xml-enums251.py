# SPDX-License-Identifier: MPL-2.0
"""Make the ODF token and string conversion tables constant-initializable."""
from pathlib import Path
import re
import sys

header = Path('xmloff/xmlement.hxx')
unit = Path('include')/header
writer = 'sw/source/filter/xml/xmlithlp'


def edit(text):
    # Keep the casts, field widths and MSVC-only specialization as supplied.
    for decl in (
            'SvXMLEnumMapEntry(::xmloff::token::XMLTokenEnum eToken_, EnumT nValue_)',
            'SvXMLEnumStringMapEntry(const char * pName_, sal_Int32 nNameLength_, EnumT nValue_)'):
        before = '\n    '+decl+'\n'
        if text.count(before) != 1:
            raise ValueError('review enum constructor '+decl)
        text = text.replace(before, '\n    constexpr '+decl+'\n')
    return text


def generate(src, include):
    out = include/header
    out.parent.mkdir(parents=True, exist_ok=True)
    data = edit((src/'include'/header).read_text())
    with out.open('x') as stream:
        stream.write(data)


def producers(src):
    # A control and trial are required for every unit defining map arrays,
    # including function-local arrays and the three XML recipe overlays.
    paths = list((src/'xmloff/source').rglob('*.cxx'))+[src/(writer+'.cxx')]
    result = {}
    for path in paths:
        count = len(re.findall(r'SvXMLEnum(?:String)?MapEntry<[^>\n]+>[^\n;]*\[\]',
                               path.read_text()))
        if count:
            result[path.relative_to(src).with_suffix('').as_posix()] = count
    if len(result) != 50 or result.get(writer) != 9 or sum(result.values()) != 189:
        raise ValueError(('review XML table producers', result))
    return result


if __name__ == '__main__':
    src, include = map(Path, sys.argv[1:])
    rows = producers(src)
    generate(src, include)
    print(len(rows), 'units,', sum(rows.values()), 'arrays')
