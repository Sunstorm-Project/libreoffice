# SPDX-License-Identifier: MPL-2.0
"""Keep Draw's shape and style services out of dedicated ODF side streams."""
from hashlib import sha256
from pathlib import Path
from textwrap import indent

sources = {
    'xmloff/source/draw/sdxmlimp.cxx':'2e5c10f01bb0f0ee764f5246f9ae123961c9a51c7d0c42e3a6ce51dbef86e8d8',
    'xmloff/source/draw/sdxmlexp.cxx':'e9a5079c2d5a296b4b2683e70867f9a4d9a716d947059a54612960d04bfc4fdc',
}


def guard(text, start, end, condition, setup=''):
    a = text.index(start)
    b = text.index(end, a)
    pad = start[:len(start)-len(start.lstrip())]
    block = text[a:b].rstrip('\n')
    return (text[:a]+setup+pad+'if ('+condition+')\n'+pad+'{\n'
            +indent(block,'    ')+'\n'+pad+'}'+text[a+len(block):])


def reader(text):
    text = guard(text,'    // prepare access to styles','    if (!mbLoadDoc)',
                 '!bSideStream','''    const auto stream = getImportFlags();
    const bool bSideStream = stream == SvXMLImportFlags::SETTINGS || stream == SvXMLImportFlags::META;
''')
    # Keep both XDrawPagesSupplier checks, even when no page will be read.
    pos = text.index('    if( mxDocDrawPages.is() &&')
    return text[:pos]+'''    if (bSideStream)
        return;

'''+text[pos:]


def writer(text):
    text = guard(text,'    // prepare factory parts','    // prepare access to master pages',
                 'bWriteStyles','''    const SvXMLExportFlags modifiers = SvXMLExportFlags::OASIS | SvXMLExportFlags::PRETTY;
    const SvXMLExportFlags stream = getExportFlags() & ~modifiers;
    const bool bSettingsOnly = stream == SvXMLExportFlags::SETTINGS;
    const bool bWriteStyles = !bSettingsOnly && stream != SvXMLExportFlags::META;
''')
    for prefix in ('maMasterPagesStyleNames','maDrawPagesStyleNames'):
        text = guard(text,'            '+prefix+'.insert','\n        }','bWriteStyles')
    # Metadata still needs the recursive ObjectCount, including notes and masters.
    text = guard(text,'    // prepare access to master pages','    // add namespaces','!bSettingsOnly')
    return guard(text,'    GetShapeExport()->enableLayerExport();','\n}', 'bWriteStyles')


def apply(src, out, control=False):
    updates = {}
    for (path,digest),transform in zip(sources.items(),(reader,writer),strict=True):
        data = (src/path).read_bytes()
        if sha256(data).hexdigest()!=digest:
            raise ValueError('review Draw stream initialization in '+path)
        updates[out/path] = data.decode() if control else transform(data.decode())
    for dest,text in updates.items():
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('w' if src==out else 'x') as file:
            file.write(text)


if __name__ == '__main__':
    import sys
    apply(Path(sys.argv[1]),Path(sys.argv[1]))
