# SPDX-License-Identifier: MPL-2.0
"""Keep native ODF import cleanup and stream export independent of unused services."""
from hashlib import sha256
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


def uri_factory(text):
    # Resolving the factory is outside the parse exception handler. A missing
    # service must fail on first use, rather than being treated as a bad URL.
    create = 'uri::UriReferenceFactory::create(comphelper::getProcessComponentContext())'
    text = replace(text, ':    mxUriReferenceFactory( '+create+' ),\n', ':\n')
    parse = '        try\n        {\n            xUriRef = mpImpl->mxUriReferenceFactory->parse( rValue );'
    text = replace(text, parse, '        if (!mpImpl->mxUriReferenceFactory.is())\n'
                   '            mpImpl->mxUriReferenceFactory = '+create+';\n'+parse)
    return text


def numbers(text):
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


def resolvers(text):
    # Keep injected references in the original public class. Only helpers
    # created by exportDoc belong to the operation and need disposal.
    anchor = '    SvXMLExport_Impl();'
    text = replace(text, anchor, anchor + """
    struct StreamResolvers
    {
        StreamResolvers*& active;
        StreamResolvers* previous;
        uno::Reference<document::XGraphicStorageHandler> graphics;
        uno::Reference<document::XEmbeddedObjectResolver> objects;

        explicit StreamResolvers(StreamResolvers*& slot)
            : active(slot), previous(slot) { active = this; }
        StreamResolvers(const StreamResolvers&) = delete;
        StreamResolvers& operator=(const StreamResolvers&) = delete;

        template<class T> static void dispose(uno::Reference<T>& item)
        {
            if (item.is())
            {
                uno::Reference<T> owned(std::move(item));
                uno::Reference<lang::XComponent> component(owned, uno::UNO_QUERY_THROW);
                component->dispose();
            }
        }

        void close()
        {
            active = previous;
            dispose(graphics);
            dispose(objects);
        }

        ~StreamResolvers()
        {
            active = previous;
            // During unwinding retain the original export error, even if
            // both helpers also fail to close.
            auto release = [](auto& item) {
                try { dispose(item); }
                catch (...) { SAL_WARN("xmloff.core", "Resolver cleanup failed during export"); }
            };
            release(graphics);
            release(objects);
        }
    };
    StreamResolvers* stream = nullptr;

    const auto& graphicHandler(const uno::Reference<document::XGraphicStorageHandler>& supplied)
    {
        if (!stream || supplied.is())
            return supplied;
        auto& result = stream->graphics;
        if (!result.is())
        {
            result = SvXMLGraphicHelper::Create(nullptr, SvXMLGraphicHelperMode::Write);
            if (!result.is())
                throw uno::RuntimeException(u"Cannot create XML graphic storage handler"_ustr);
        }
        return result;
    }

    const auto& objectResolver(const uno::Reference<document::XEmbeddedObjectResolver>& supplied,
                               const uno::Reference<frame::XModel>& model)
    {
        if (!stream || supplied.is())
            return supplied;
        auto& result = stream->objects;
        if (!result.is())
        {
            uno::Reference<lang::XMultiServiceFactory> factory(model, uno::UNO_QUERY_THROW);
            result.set(factory->createInstance(
                u"com.sun.star.document.ExportEmbeddedObjectResolver"_ustr), uno::UNO_QUERY_THROW);
        }
        return result;
    }
""")
    start = text.index('    bool bOwnGraphicResolver = false;')
    end = text.index('    if( (getExportFlags() & SvXMLExportFlags::OASIS)', start)
    close = text.index('    if( bOwnGraphicResolver )', end)
    done = text.index('    return ERRCODE_NONE;', close)
    if (text[start:end].count('xFactory->createInstance(') != 1
            or text[close:done].count('xComp->dispose();') != 2):
        raise ValueError('review XML resolver ownership')
    text = (text[:start] + '    SvXMLExport_Impl::StreamResolvers resolvers(mpImpl->stream);\n'
            + text[end:close] + '    resolvers.close();\n' + text[done:])
    graphic = 'mpImpl->graphicHandler(mxGraphicStorageHandler)'
    objects = 'mpImpl->objectResolver(mxEmbeddedResolver, mxModel)'
    text = replace(text, """    else
    {
        if (mxGraphicStorageHandler.is())
        {
            if (!(getExportFlags() & SvXMLExportFlags::EMBEDDED))
                sURL = mxGraphicStorageHandler->saveGraphicByName(rxGraphic, rOutMimeType, rRequestedName);
        }
    }""", """    else if (!(getExportFlags() & SvXMLExportFlags::EMBEDDED))
    {
        if (const auto& handler = """ + graphic + """; handler.is())
            sURL = handler->saveGraphicByName(rxGraphic, rOutMimeType, rRequestedName);
    }""")
    text = replace(text, '    if (mxGraphicStorageHandler.is())',
                   '    if (const auto& handler = ' + graphic + '; handler.is())')
    text = replace(text, """    if ((getExportFlags() & SvXMLExportFlags::EMBEDDED) &&
        mxGraphicStorageHandler.is())""", """    if (!(getExportFlags() & SvXMLExportFlags::EMBEDDED))
        return false;
    if (const auto& handler = """ + graphic + '; handler.is())')
    text = replace(text, 'mxGraphicStorageHandler->createInputStream(', 'handler->createInputStream(', 2)
    for name, result in [('AddEmbeddedObject', 'GetRelativeReference(rEmbeddedObjectURL)'),
                         ('AddEmbeddedObjectAsBase64', 'false')]:
        start = text.index('SvXMLExport::' + name + '(')
        end = text.index('\n}', start)
        body = replace(text[start:end], '    if (bSupportedURL && mxEmbeddedResolver.is())',
                       '    if (!bSupportedURL)\n        return ' + result + ';\n'
                       '    if (const auto& resolver = ' + objects + '; resolver.is())')
        text = text[:start] + body.replace('mxEmbeddedResolver->', 'resolver->').replace(
            'xNA( mxEmbeddedResolver,', 'xNA( resolver,') + text[end:]
    return text


def export(text):
    if sha256(text.encode()).hexdigest() != '3427e82e1a80291f8294d476d7193e4fc9b774e0d957a7eff78a51bfcb48b015':
        raise ValueError('review upstream XML export consumers and resolver lifetime')
    return resolvers(numbers(uri_factory(text)))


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
