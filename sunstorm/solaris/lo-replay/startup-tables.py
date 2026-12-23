# SPDX-License-Identifier: MPL-2.0
"""Keep the original localized font aliases and XML namespace registration order."""
import json
from pathlib import Path
import re
import runpy
import sys


def aliases(source):
    begin = '        typedef std::unordered_map<OUString, OUString> FontNameDictionary;'
    table = '        static FontNameDictionary const aDictionary = {'
    end = '''        FontNameDictionary::const_iterator it = aDictionary.find( rNameStr );
        if( it != aDictionary.end() )
            rNameStr = it->second;'''
    if any(source.count(s) != 1 for s in (begin, table, end, 'if( bNeedTranslation )')):
        raise ValueError('review font search')
    first = source.index(begin)
    last = source.index(end)
    init = source[source.index(table)+len(table):last]
    init = re.sub(r'(?m)^\s*//[^\n]*', '', init).strip()
    row = re.compile(r'\{u"((?:[a-zA-Z0-9-]|\\u[0-9A-Fa-f]{4})+)"_ustr,\s*"([a-z0-9]+)"\}')
    if source[first:source.index(table)].strip() != begin.strip() or not init.endswith('};'):
        raise ValueError('review font alias initializer')
    fields = re.split(r',\s*(?=\{)', init[:-2])
    pairs = {}
    for field in fields:
        match = row.fullmatch(field)
        if not match:
            raise ValueError('unexpected font alias '+field)
        name = json.loads('"'+match[1]+'"')
        if any(ord(c) > 65535 or ord(c) < 32 or 0xd800 <= ord(c) <= 0xdfff for c in name):
            raise ValueError('review UTF-16 font alias')
        # libstdc++ inserts the first spelling of each duplicate key.
        pairs.setdefault(name, (match[1], match[2]))
    if (len(fields), len(pairs)) != (155, 153):
        raise ValueError('review localized font alias coverage')
    offset = 0
    names, positions = [], []
    # Three octal digits keep a leading digit in the next name separate.
    for name, (encoded, english) in sorted(pairs.items()):
        names.append(f'            u"{encoded}\\000{english}\\000"')
        positions.append(f'            {{ {offset}, {offset+len(name)+1} }},')
        offset += len(name)+len(english)+2
    if offset > 65535:
        raise ValueError('font alias offsets exceed 16 bits')
    strings = '\n'.join(names)
    text = '''        static constexpr char16_t names[] =
'''+strings+''';
        static constexpr struct { sal_uInt16 key, value; } offsets[] = {
'''+'\n'.join(positions)+'''
        };
        const std::u16string_view name(rNameStr);
        size_t lo = 0, hi = sizeof(offsets)/sizeof(offsets[0]);
        while (lo < hi)
        {
            const size_t mid = lo + (hi-lo)/2;
            const int order = name.compare(names + offsets[mid].key);
            if (order == 0)
                return OUString(names + offsets[mid].value);
            if (order < 0)
                hi = mid;
            else
                lo = mid + 1;
        }'''
    return source[:first]+text+source[last+len(end):]


def namespaces(source):
    setup = 'void SvXMLImport::initializeNamespaceMaps()'
    follow = 'void SvXMLImport::registerNamespaces()'
    if source.count(setup) != 1 or source.count(follow) != 1:
        raise ValueError('review XML namespace initialization')
    start = source.index('    mapTokenToNamespace(', source.index(setup))
    end = source.index('\n}', start)
    lines = source[start:end].splitlines()
    row = re.compile(r'    mapTokenToNamespace\(\s*(XML_NAMESPACE_\w+),\s*(XML_\w+),\s*(XML_\w+)\s*\);(?:\s*//.*)?')
    rows = [row.fullmatch(line) for line in lines]
    if (len(rows) != 78 or not all(rows) or end >= source.index(follow) or
            source.count('mapTokenToNamespace(') != len(rows)):
        raise ValueError('review XML namespace registration order')
    compact = '''    static constexpr struct { sal_Int32 token, prefix, uri; } namespaces[] = {
''' + ''.join('        { '+', '.join(m.groups())+' },\n' for m in rows) + '''    };
    for (const auto& entry : namespaces)
        mapTokenToNamespace(entry.token, entry.prefix, entry.uri);'''
    return source[:start]+compact+source[end:]+'''
// Retain the existing weak template export in the private Solaris link.
// The linker drops the uncalled anchor after emitting the shared operator.
[[gnu::used]] static void sstNamespaceTemplateExport(
    std::unordered_map<sal_Int32, std::pair<OUString, OUString>>& table, sal_Int32 token)
{
    (void)table[token + 1];
}
'''


units = {Path('unotools/source/misc/fontdefs.cxx'): aliases,
         Path('xmloff/source/core/xmlimp.cxx'): namespaces}


length_header = Path('include/o3tl/unit_conversion.hxx')


def lengths(source):
    # C++ inline variables retain constant evaluation, with one COMDAT per
    # link. Keep the table local even in a library built with default visibility.
    line = 'constexpr auto aLengthMDArray = prepareMDArray(mdBaseLen);'
    if source.splitlines().count(line) != 1 or source.count('aLengthMDArray') != 4:
        raise ValueError('review o3tl length matrix')
    return source.replace(line, '[[gnu::visibility("hidden")]] inline ' + line)


def length_overlay(src, out):
    target = out/length_header
    text = lengths((src/length_header).read_text())
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('w' if src == out else 'x') as stream:
        stream.write(text)


def apply(src, out):
    changes = {file: render((src/file).read_text()) for file,render in units.items()}
    for file, text in changes.items():
        (out/file).parent.mkdir(parents=True, exist_ok=True)
        with (out/file).open('w' if src == out else 'x') as stream:
            stream.write(text)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    apply(root, root)
    length_overlay(root, root)
    # Apply the same edits as the incremental desktop and Writer recipes.
    # A clean gbuild must see the header in every translation unit.
    media = Path(__file__).resolve().parent/'media251'
    for name in ('addon-demand251.py','exchange-demand251.py','xml-enums251.py'):
        recipe = runpy.run_path(str(media/name))
        file = root/recipe['unit']
        file.write_text(recipe['edit'](file.read_text()))
    runpy.run_path(str(media/'metadata-demand251.py'))['apply'](root, root)
