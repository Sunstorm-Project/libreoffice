# SPDX-License-Identifier: MPL-2.0
"""Construct Writer's ODF table mappers only on paths that can use them."""
from pathlib import Path
import re


def once(text, old, new):
    if text.count(old)!=1:
        raise ValueError('review Writer table mapper lifetime: '+old)
    return text.replace(old,new)


def reader(text):
    return once(text,'    InitItemImport();\n','')


def items(text):
    # The mapper is assigned last, after all maps and the unit converter.
    # Leave existing destruction and first-use exception handling intact.
    init = text[text.index('void SwXMLImport::InitItemImport()'):text.index('void SwXMLImport::FinitItemImport()')]
    if (init.count('new SvXMLItemMapEntries')!=4
            or not init.rstrip().endswith('m_pTableItemMapper.reset( new SwXMLImportTableItemMapper_Impl( m_xTableItemMap ) );\n}')):
        raise ValueError('review Writer item initialization order')
    marker = '    SvXMLItemMapEntriesRef xItemMap;'
    return once(text,marker,'''    if (!m_pTableItemMapper)
        InitItemImport();

'''+marker)


def writer(text):
    # Column widths and brush export also use the shared twip converter.
    # Only the two dedicated side streams can omit the complete group.
    return once(text,'    InitItemExport();','''    const SvXMLExportFlags modifiers = SvXMLExportFlags::OASIS | SvXMLExportFlags::PRETTY;
    const SvXMLExportFlags stream = nExportFlags & ~modifiers;
    if (stream != SvXMLExportFlags::META && stream != SvXMLExportFlags::SETTINGS)
        InitItemExport();''')


units = {'sw/source/filter/xml/'+name:fn for name,fn in
         [('xmlimp',reader),('xmlitemi',items),('xmlexp',writer)]}


def generate(src):
    base = src/'sw/source/filter/xml'
    use = re.compile(r'\b(?:GetTableItemMapper|m_pTwipUnitConv)\b')
    for path in base.glob('*.cxx'):
        if path.name!='xmlitemi.cxx' and use.search(path.read_text()):
            raise ValueError('review Writer import mapper consumer '+str(path))
    return {Path(stem+'.cxx'):fn((src/(stem+'.cxx')).read_text()) for stem,fn in units.items()}


if __name__ == '__main__':
    import sys
    src = Path(sys.argv[1])
    for path,text in generate(src).items():
        (src/path).write_text(text)
