# SPDX-License-Identifier: MPL-2.0
"""Exercise generated metadata indexing and first-use paths with host fixtures."""
from pathlib import Path
from textwrap import indent
import runpy
import subprocess
import sys
import tempfile


def section(text, first, last):
    pos = text.index(first)
    return text[pos:text.index(last, pos)]


def test(src):
    here = Path(__file__).resolve().parent
    transforms = runpy.run_path(str(here/'metadata-demand251.py'))['units']
    original = [(src/file).read_text() for file in transforms]
    doc, paths = [fn(s) for fn, s in zip(transforms.values(), original, strict=True)]
    for i, anchor in [(0,'"meta:generator",'), (0,'init(g, createDOM());'),
                      (1,'u"$(work)"_ustr'), (1,'OUString aSubString ')]:
        try:
            list(transforms.values())[i](original[i].replace(anchor,'changed'))
        except ValueError:
            continue
        raise AssertionError(anchor)
    for text, token, count in [
        (doc,'ensureDocument251(',5), (doc,'m_pending251.reset();',4), (doc,'createUserDefined(g);',2),
        (doc,'init(g, createDOM());',0), (doc,'getChildNodeListByName(',0),
        (doc,'updateUserDefinedAndAttributes(g, extras251());',1),
        (doc,'updateUserDefinedAndAttributes(g, extras);',1), (doc,'propsToStrings(props)',1),
        (paths,'value251(nIndex)',2), (paths,'m_pathReady251 = false;',2),
        (paths,'m_aPreDefVarMap',0), (paths,'m_FixedVarNames',0)]:
        if text.count(token) != count:
            raise ValueError((token,text.count(token)))
    def method(name, first, last):
        return section(doc[doc.index('SfxDocumentMetaData::'+name+'('):],first,last)

    items = {
        'PENDING': section(doc,'struct PendingMeta251 {','class SfxDocumentMetaData:'),
        'WRITE': method('setMetaText','        const auto slot =','        Node251 xNode'),
        'LIST': method('setMetaList','    if (!m_xDoc.is())', '    assert((i_pAttrs'),
        'LISTREAD': method('getMetaList','    if (!m_xDoc.is())','    std::vector<css::uno'),
        'READ': method('getMetaText','    if (!m_xDoc.is())','    css::uno::Reference'),
        'ATTR': method('getMetaAttr','    if (!m_xDoc.is())','    css::uno::Reference'),
        'STATS': method('setDocumentStatistics','        if (!m_xDoc.is())','\n    }\n    setModified(true);'),
        'CLONE': method('createClone','    if (!m_xDoc.is()', '        return css::uno::Reference'),
        'FIELDS': section(doc,'constexpr std::u16string_view fields251','constexpr OUStringLiteral s_nsXLink'),
        'INDEX': section(doc,'void SfxDocumentMetaData::ensureDocument251(', '// initialize state from DOM tree'),
        'VARIABLES': section(paths,'enum PreDefVariable','typedef comphelper::'),
        'ORDER': section(paths,'std::array<ReSubstFixedVarOrder','\n};'),
        'INITIALIZE': section(paths,'void SubstitutePathVariables::impl_initialize()', 'void SAL_CALL SubstitutePathVariables::initialize'),
        'VALUE': section(paths,'const OUString& SubstitutePathVariables::value251(', 'OUString SubstitutePathVariables::impl_substituteVariable'),
        'SORT': section(paths,'if (!m_reverseCount251)', '// Get transient predefined path variable')
    }
    text = (here/'check-metadata-demand251.cxx').read_text()
    for key, code in items.items():
        token = '@'+key+'@'
        if text.count(token)!=1:
            raise ValueError(token)
        text = text.replace(token,indent(code, '    ') if key in ('READ','ATTR','CLONE','LISTREAD','LIST') else code)
    with tempfile.TemporaryDirectory() as tmp:
        source, exe = Path(tmp)/'test.cxx', Path(tmp)/'test'
        source.write_text(text)
        subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        source,'-o',exe],check=True)
        subprocess.run([exe],check=True)
    print('Four upstream mutations rejected')


def audit(previous, current):
    from collections import Counter
    stage = runpy.run_path(str(Path(__file__).with_name('resident-stage251.py')))
    removed = stage['metadata_exports']()
    expected = Counter((name.encode(), 34, 0, True, 1) for name in removed)

    def contract(path):
        elf = stage['Executable'](path.read_bytes())
        return Counter((n, row[3], row[4], row[5] != 0, stage['version'](elf, i))
                       for i, (n, row) in enumerate(zip(elf.names, elf.sy, strict=True)))

    def compare(old, new):
        if old != new + expected:
            raise ValueError('unexpected ABI change')

    for sub in ['inputs/desktop/control', 'inputs/desktop/trial',
                'newplain/tree/libreoffice/program', 'install/tree/libreoffice/program']:
        old, new = [contract(top/sub/'soffice.bin') for top in (previous, current)]
        compare(old, new)
        key = next(iter(expected))
        for bad in [new + Counter([key]), new + Counter([(b'extra',34,0,True,1)])]:
            try:
                compare(old, bad)
            except ValueError:
                continue
            raise AssertionError('did not reject ABI change')
        if sub.endswith('/program'):
            for top in (previous, current):
                libraries = [f for f in (top/sub).iterdir() if f.is_file() and '.so' in f.name]
                if not libraries:
                    raise ValueError('no libraries in '+str(top/sub))
                for lib in libraries:
                    obj = stage['Image'](lib)
                    if removed & (obj.refs | obj.weak_refs):
                        raise ValueError(('private map consumer',lib))
                    data = lib.read_bytes()
                    if any(name.encode() in data for name in removed):
                        raise ValueError(('private name in library',lib))
        print(sub,len(old),len(new),'only five private weak functions removed')


if __name__ == '__main__':
    test(Path(sys.argv[1]))
    if sys.argv[2:]:
        audit(*map(Path,sys.argv[2:]))
