# SPDX-License-Identifier: MPL-2.0
"""Keep native ODF import cleanup and stream export independent of unused services."""
from pathlib import Path
import sys

editors = {
    'sw': ('unotxdoc.hxx', 'SwXTextDocument', 'swxml', 'xModelComp', 'm_x'),
    'sc': ('docuno.hxx', 'ScModelObj', 'xmlwrap', 'xModel', 'xDraw'),
    'sd': ('unomodel.hxx', 'SdXImpressDocument', 'sdxmlwrp', 'mxModel', 'mx'),
}
export_unit = 'xmloff/source/core/xmlexp.cxx'


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review ODF service lifetime', old, text.count(old)))
    return text.replace(old, new)


def editor(module, header, source):
    name, model, _, component, prefix = editors[module]
    names = ('GradientTable', 'HatchTable', 'BitmapTable', 'TransGradientTable',
             'MarkerTable', 'DashTable')
    if module == 'sc':
        names = ('GradTab', 'HatchTab', 'BitmapTab', 'TrGradTab', 'MarkerTab', 'DashTab')
    fields = [prefix + key for key in names]
    for field in fields:
        if header.count(field + ';') != 1:
            raise ValueError(('review model cache', field))
    # An inline visitor keeps the private fields private and adds no virtual
    # methods, exported functions or per-document state. Preserve cleanup order.
    start = header.index('public:', header.index(fields[0] + ';'))
    method = """
    template<class Visitor> void visitCachedDrawingTables(const Visitor& visit) const
    {
""" + ''.join('        if ('+key+'.is()) visit('+key+');\n' for key in fields) + '    }\n'
    header = header[:start] + 'public:\n' + method + header[start+7:]
    target = 'pModel'
    if module == 'sw':
        anchor = '    SwXDocumentPropertyHelper * GetPropertyHelper ();'
        header = replace(header, anchor, anchor + """
    const SwXDocumentPropertyHelper* peekPropertyHelper() const { return mxPropertyHelper.get(); }""")
        target = 'pHelper'
    include = '#include <svx/xmleohlp.hxx>'
    extra = ['com/sun/star/util/XCancellable.hpp', 'com/sun/star/uno/RuntimeException.hpp',
             'comphelper/diagnose_ex.hxx', 'vcl/svapp.hxx', name]
    source = replace(source, include, include + ''.join(
        '\n#include <'+file+'>' for file in extra if '#include <'+file+'>' not in source))
    body = """    {
        SolarMutexGuard guard;
        auto* pModel = dynamic_cast<MODEL*>(COMPONENT.get());
        if (!pModel)
            throw css::uno::RuntimeException(u"Expected native ODF document model"_ustr);
        try
        {
""" + ("""            if (auto* pHelper = pModel->peekPropertyHelper())
    """ if module == 'sw' else '') + """            TARGET->visitCachedDrawingTables([](const auto& xTable) {
                css::uno::Reference<css::util::XCancellable> xCancel(xTable, css::uno::UNO_QUERY);
                if (xCancel.is())
                    xCancel->cancel();
            });
        }
        catch (const css::uno::Exception&)
        {
            TOOLS_WARN_EXCEPTION("svx", "dropUnusedNamedItems(): exception during clearing of unused named items");
        }
    }"""
    source = replace(source, '    ::svx::DropUnusedNamedItems('+component+');',
                     body.replace('MODEL', model).replace('COMPONENT', component).replace('TARGET', target))
    return header, source


def export(text):
    # Resolving the factory is outside the parse exception handler. A missing
    # service must fail on first use, rather than being treated as a bad URL.
    create = 'uri::UriReferenceFactory::create(comphelper::getProcessComponentContext())'
    text = replace(text, ':    mxUriReferenceFactory( '+create+' ),\n', ':\n')
    parse = '        try\n        {\n            xUriRef = mpImpl->mxUriReferenceFactory->parse( rValue );'
    text = replace(text, parse, '        if (!mpImpl->mxUriReferenceFactory.is())\n'
                   '            mpImpl->mxUriReferenceFactory = '+create+';\n'+parse)
    # Keep the exporter in its original unique_ptr, including when the public
    # inline SetNumberFormatsSupplier overrides it. Only the private impl grows.
    anchor = '    SvXMLExport_Impl();'
    text = replace(text, anchor, anchor + """

    // Non-style streams can still ask for numeric styles. Remember the
    // supplier at binding time without fetching its formatter or locale.
    struct PendingNumbers
    {
        SvXMLExport& owner;
        std::unique_ptr<SvXMLNumFmtExport>& slot;
        css::uno::Reference<css::util::XNumberFormatsSupplier> supplier;
    };
    std::optional<PendingNumbers> moPendingNumbers;

    void bindNumbers(SvXMLExport& owner, std::unique_ptr<SvXMLNumFmtExport>& slot,
                     const css::uno::Reference<css::util::XNumberFormatsSupplier>& supplier,
                     SvXMLExportFlags flags)
    {
        if (flags & (SvXMLExportFlags::AUTOSTYLES | SvXMLExportFlags::STYLES))
        {
            slot.reset(new SvXMLNumFmtExport(owner, supplier));
            moPendingNumbers.reset();
            return;
        }
        slot.reset();
        moPendingNumbers.emplace(PendingNumbers{owner, slot, supplier});
    }

    void requireNumbers()
    {
        if (!moPendingNumbers)
            return;
        auto& pending = *moPendingNumbers;
        if (!pending.slot)
            pending.slot.reset(new SvXMLNumFmtExport(pending.owner, pending.supplier));
        moPendingNumbers.reset();
    }
""")
    text = replace(text, 'mpNumExport.reset( new SvXMLNumFmtExport(*this, mxNumberFormatsSupplier) );',
                   'mpImpl->bindNumbers(*this, mpNumExport, mxNumberFormatsSupplier, mnExportFlags);', 4)
    text = replace(text, 'mxNumberFormatsSupplier.is() && mpNumExport == nullptr)',
                   'mxNumberFormatsSupplier.is() && !mpNumExport && !mpImpl->moPendingNumbers)')
    text = replace(text, '    if(mpNumExport)\n',
                   '    mpImpl->requireNumbers();\n    if(mpNumExport)\n', 4)
    return replace(text, '    return ( mpNumExport != nullptr )',
                   '    mpImpl->requireNumbers();\n    return ( mpNumExport != nullptr )')


def generate(root):
    files = {}
    for module, (name, _, stem, _, _) in editors.items():
        header = Path(module)/'inc'/name
        source = Path(module)/'source/filter/xml'/(stem+'.cxx')
        files[header], files[source] = editor(module, (root/header).read_text(), (root/source).read_text())
    files[Path(export_unit)] = export((root/export_unit).read_text())
    return files


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for path, data in generate(root).items():
        (root/path).write_text(data)
