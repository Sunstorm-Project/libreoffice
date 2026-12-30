# SPDX-License-Identifier: MPL-2.0
"""Keep Calc metadata and settings streams independent of cell and shape style maps."""
from textwrap import indent


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(('review Calc XML stream ownership', before[:80]))
    return text.replace(before, after)


shape_factory = '''    auto* shapes = new XMLTableShapeImportHelper(*this);
    if (auto* styles = SvXMLImport::GetAutoStyles())
        shapes->SetAutoStylesContext(styles);
    return shapes;'''


def reader(text):
    # The shared importer no longer creates this entire mapper chain
    # merely to forward the sheet's automatic styles. Bind on first use.
    text = once(text,'    return new XMLTableShapeImportHelper(*this);',shape_factory)
    # Only XMLTableStylesContext consumes these four mappers. Both the named
    # and automatic style contexts are made via this one factory. Do not infer
    # which tables are needed from a file extension or a sheet count.
    factory = '    xScPropHdlFactory = new XMLScPropHdlFactory;'
    first = text.index(factory)
    last = text.index('\n\n', first)
    group = text[first:last]
    names = ['x'+kind+'StylesPropertySetMapper' for kind in ('Cell','Column','Row','Table')]
    if (len(group.splitlines()) != 5 or group.count('new XMLPropertySetMapper(')!=4
            or any(text.count(name)!=1 for name in names) or text.count('xScPropHdlFactory')!=5):
        raise ValueError('review Calc style map consumers')
    text = once(text,group+'\n\n','')
    # Check the last successful assignment. If a constructor throws, the
    # exception propagates and the entire group can be retried.
    start = '    SvXMLImportContext* pContext = new XMLTableStylesContext('
    return once(text,start,'''    if (!xTableStylesPropertySetMapper.is())
    {
'''+indent(group,'    ')+'''
    }
'''+start)


def wrapper(text):
    # Creating note captions may itself allocate a drawing layer. Inspect
    # the current document after that operation, never the earlier lock.
    if '        if (rDoc.GetDrawLayer())' in text:
        raise ValueError('review Calc page guard')
    start = text.index('        // sorting wants to create undo actions')
    stop = text.index('        uno::Reference<task::XStatusIndicator> xStatusIndicator',start)
    sort = text[start:stop]
    if (text.index('rDoc.CreateAllNoteCaptions();') >= start or
            sort.count('xmloff::FixZOrder(')!=1 or sort.count('xDPS->getDrawPages()')!=1):
        raise ValueError('review Calc drawing order')
    return once(text,sort,'        if (rDoc.GetDrawLayer())\n        {\n'
                +indent(sort.rstrip(),'    ')+'\n        }\n\n')


def writer(text):
    if 'const auto stream = getExportFlags()' in text or 'if (xScPropHdlFactory.is())' in text:
        raise ValueError('review Calc stream guard')
    # Ordinary and OASIS metadata still compute shared statistics, shapes
    # and note data. The next content exporter consumes that shared data.
    # Keep the original guard for the external table name. Only the
    # dedicated metadata and settings exporters can skip the whole chain.
    marker = '    pCellStyles.reset( new ScFormatRangeStyles() );'
    text = once(text,marker,'''    const SvXMLExportFlags modifiers = SvXMLExportFlags::OASIS | SvXMLExportFlags::PRETTY;
    const SvXMLExportFlags stream = getExportFlags() & ~modifiers;
    if (stream == SvXMLExportFlags::META || stream == SvXMLExportFlags::SETTINGS)
        return;

'''+marker)
    # A metadata-only exporter has no registered families or entries. Retain
    # ClearEntries for combined exports to avoid leaking prior style names.
    clear = '    GetAutoStylePool()->ClearEntries();'
    text = once(text,clear,'    if (xScPropHdlFactory.is())\n    '+clear)
    tracking = '    pChangeTrackingExportHelper.reset(new ScChangeTrackingExportHelper(*pDoc, *this));'
    text = once(text,tracking,'    if (xScPropHdlFactory.is())\n    '+tracking)
    # Keep the sheet count and shared ranges. A sheet page query calls
    # MakeDrawLayer even if no shapes, forms or notes exist.
    marker = 'void ScXMLExport::CollectSharedData(SCTAB& nTableCount, sal_Int32& nShapesCount)'
    text = once(text,marker,'''static bool isNativeSheetModel(const css::frame::XModel& model)
{
    return typeid(model) == typeid(ScModelObj);
}

'''+marker)
    shared = '    pSharedData.reset(new ScMySharedData(nTableCount));'
    count = text.index('    nTableCount = xIndex->getCount();')
    index = text.index(shared,count)
    loop = text.index('    for (SCTAB nTable = 0; nTable < nTableCount; ++nTable)',index)
    if 'ScDocument* pDoc = GetDocument();' not in text[index:loop]:
        raise ValueError('review shape collection')
    text = text[:loop]+'''    if (pDoc && !pDoc->GetDrawLayer() && isNativeSheetModel(*GetModel().get()))
        return;

'''+text[loop:]
    # Only the native factory is known to use MakeDrawLayer for every
    # named table. Other model implementations may supply their own.
    return once(text,'    SvXMLExport::ExportStyles_(bUsed);','''    const ScDocument* pStyleDoc = GetDocument();
    if (!pStyleDoc || pStyleDoc->GetDrawLayer() || !GetModel().is()
        || !isNativeSheetModel(*GetModel().get()))
        SvXMLExport::ExportStyles_(bUsed);''')


def apply(src):
    xml = src/'sc/source/filter/xml'
    files = [(xml/(name+'.cxx'),fn) for name,fn in [('xmlimprt',reader),('xmlexprt',writer),('xmlwrap',wrapper)]]
    updates = {path:fn(path.read_text()) for path,fn in files}
    for path,text in updates.items():
        path.write_text(text)


if __name__ == '__main__':
    from pathlib import Path
    import sys
    apply(Path(sys.argv[1]))
