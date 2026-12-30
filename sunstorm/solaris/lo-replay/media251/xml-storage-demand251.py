# SPDX-License-Identifier: MPL-2.0
"""Avoid creating a document package to bind Draw's standalone style importer."""
from pathlib import Path
from textwrap import indent
import re
import runpy
import sys

unit = Path('xmloff/source/core/xmlimp.cxx')
here = Path(__file__).resolve().parent
fields = '''    bool mbIsOOoXML;
    bool mbStandaloneStyles251 = false;
    bool mbCheckFormat251 = false;'''
selection = '''    mpImpl->mbStandaloneStyles251 = false;
    if (mpImpl->implementationName == u"XMLDrawStylesImportOasis" && aArguments.getLength() == 1)
    {
        beans::PropertyValue option251;
        if ((aArguments[0] >>= option251) && option251.Name == u"OrganizerMode")
            option251.Value >>= mpImpl->mbStandaloneStyles251;
    }'''
bind = '''    mpImpl->mbCheckFormat251 = true;
    if (!mpImpl->mbStandaloneStyles251 || mpImpl->mxSourceStorage.is())
        (void)IsOOoXML();
'''


def once(text, before, after):
    if text.count(before)!=1:
        raise ValueError(('review XML target binding', before[:64]))
    return text.replace(before,after)


# Writer returns before its protected getter checks on metadata and settings.
# Content, styles and combined streams still install persistence-aware helpers.
readers = tuple(prefix + stream + suffix
                for prefix, suffix in (('XMLDraw','ImportOasis'),
                                       ('com.sun.star.comp.Calc.XMLOasis','Importer'))
                for stream in ('','Styles','Content','Meta','Settings')) + (
                    'com.sun.star.comp.Writer.XMLOasisMetaImporter',
                    'com.sun.star.comp.Writer.XMLOasisSettingsImporter')
resolver_state = '''    bool importing251 = false;
    uno::Reference<document::XGraphicStorageHandler> graphics251;
    uno::Reference<document::XEmbeddedObjectResolver> objects251;

    const auto& graphicsFor251(const uno::Reference<document::XGraphicStorageHandler>& supplied)
    {
        if (supplied.is() || !importing251)
            return supplied;
        if (!graphics251.is())
        {
            graphics251 = SvXMLGraphicHelper::Create(nullptr, SvXMLGraphicHelperMode::Read);
            if (!graphics251.is())
                throw uno::RuntimeException(u"Cannot create XML graphic storage handler"_ustr);
        }
        return std::as_const(graphics251);
    }

    const auto& objectsFor251(const uno::Reference<document::XEmbeddedObjectResolver>& supplied,
                              const uno::Reference<frame::XModel>& model)
    {
        if (supplied.is() || !importing251)
            return supplied;
        if (!objects251.is())
        {
            uno::Reference<lang::XMultiServiceFactory> factory(model, uno::UNO_QUERY_THROW);
            objects251.set(factory->createInstance(
                u"com.sun.star.document.ImportEmbeddedObjectResolver"_ustr), uno::UNO_QUERY_THROW);
        }
        return std::as_const(objects251);
    }

    void closeImport251()
    {
        importing251 = false;
        auto graphics = std::move(graphics251);
        auto objects = std::move(objects251);
        try
        {
            if (graphics.is())
                uno::Reference<lang::XComponent>(graphics, uno::UNO_QUERY_THROW)->dispose();
        }
        catch (...)
        {
            try
            {
                if (objects.is())
                    uno::Reference<lang::XComponent>(objects, uno::UNO_QUERY_THROW)->dispose();
            }
            catch (...) { SAL_WARN("xmloff.core", "Secondary XML import cleanup failure"); }
            throw;
        }
        if (objects.is())
            uno::Reference<lang::XComponent>(objects, uno::UNO_QUERY_THROW)->dispose();
    }
'''
begin_import = '    if ('+'\n        || '.join('mpImpl->implementationName == u"'+name+'"' for name in readers)+''')
    {
        mpImpl->importing251 = true;
        return;
    }
'''


def import_resolvers(text):
    text = once(text,'    bool mbOwnGraphicResolver;',resolver_state+'\n    bool mbOwnGraphicResolver;')
    ready = '    if (mxGraphicStorageHandler.is() && mxEmbeddedResolver.is())'
    text = once(text,ready,begin_import+ready)
    finish = '    if( mpImpl->mbOwnGraphicResolver )'
    text = once(text,finish,'    mpImpl->closeImport251();\n'+finish)
    dispose = '    mxModel.clear();'
    text = once(text,dispose,'''    try
    {
        mpImpl->closeImport251();
    }
    catch (...)
    {
        SAL_WARN("xmloff.core", "XML import cleanup failed during model disposal");
    }
'''+dispose)
    # Keep repair handling, package checks and external URL handling in
    # their original scopes. No embedded resolver for an external link.
    for method, field, expr, anchor, count in (
        ('loadGraphicByURL','mxGraphicStorageHandler','graphicsFor251(mxGraphicStorageHandler)',
         '        if (mxGraphicStorageHandler.is())',3),
        ('loadGraphicFromBase64','mxGraphicStorageHandler','graphicsFor251(mxGraphicStorageHandler)',
         '    if (mxGraphicStorageHandler.is())',3),
        ('GetStreamForGraphicObjectURLFromBase64','mxGraphicStorageHandler','graphicsFor251(mxGraphicStorageHandler)',
         '    Reference< document::XBinaryStreamResolver >',1),
        ('ResolveEmbeddedObjectURL','mxEmbeddedResolver','objectsFor251(mxEmbeddedResolver, mxModel)',
         '        if ( mxEmbeddedResolver.is() )',2),
        ('GetStreamForEmbeddedObjectURLFromBase64','mxEmbeddedResolver','objectsFor251(mxEmbeddedResolver, mxModel)',
         '    if( mxEmbeddedResolver.is() )',2),
        ('ResolveEmbeddedObjectURLFromBase64','mxEmbeddedResolver','objectsFor251(mxEmbeddedResolver, mxModel)',
         '    if( mxEmbeddedResolver.is() )',2)):
        start = text.index('SvXMLImport::'+method+'(')
        end = text.index('\n}',start)
        body = text[start:end]
        if body.count(field)!=count or body.count(anchor)!=1:
            raise ValueError('review XML resolver consumer '+method)
        pos = body.index(anchor)
        body = (body[:pos]+re.match(' *',anchor).group()+'const auto& resolver251 = mpImpl->'+expr+';\n'
                +body[pos:].replace(field,'resolver251'))
        text = text[:start]+body+text[end:]
    if text.count('mxGraphicStorageHandler')!=9 or text.count('mxEmbeddedResolver')!=9:
        raise ValueError('review additional XML resolver reads')
    return text


# Calc's form and shape pages are opened by the table contexts. Writer
# couples them to its shape helper and Draw has its own style dispatcher.
# Keep those lifecycles separate. The private implementation is only used
# by xmlimp.cxx and the inline getters still call the same factories.
sheet_readers = tuple(n for n in readers if '.Calc.' in n)
sheet_query = '''    bool isSheetReader251() const
    {
        return '''+'\n            || '.join('implementationName == u"'+name+'"' for name in sheet_readers)+''';
    }
'''
form_factory = '''    auto* forms = new ::xmloff::OFormLayerXMLImport(*this);
    if (mpImpl->isSheetReader251() && mxAutoStyles.is())
        forms->setAutoStyleContext(mxAutoStyles.get());
    return forms;'''


shape = Path('xmloff/source/draw/shapeimport.cxx')
shape_binding = """    if (auto* styles = rImporter.GetAutoStyles())
    {
        const auto name = rImporter.getImplementationName();
        if (""" + '\n            || '.join('name == u"'+name+'"' for name in sheet_readers) + """)
            SetAutoStylesContext(styles);
    }"""


def shape_styles(text):
    # Keep the private setter inside the merged core. Calc must never
    # depend on a symbol that the SPARC link can localize.
    start = text.index('XMLShapeImportHelper::XMLShapeImportHelper(')
    end = text.index('\n}',start)
    if text[start:end].count('mpPresPagePropsMapper =')!=1:
        raise ValueError('review shape context binding')
    return text[:end]+'\n'+shape_binding+text[end:]


def auto_styles(text):
    text = once(text,'    OUString implementationName;', '    OUString implementationName;\n'+sheet_query)
    text = once(text,'    return new ::xmloff::OFormLayerXMLImport(*this);',form_factory)
    for member, getter, setter in (('mxShapeImport','GetShapeImport','SetAutoStylesContext'),
                                   ('mxFormImport','GetFormImport','setAutoStyleContext')):
        call = '    '+getter+'()->'+setter+'( pAutoStyles );'
        text = once(text,call,'    if ('+member+'.is() || !mpImpl->isSheetReader251())\n    '+call)
    return text


def transform(text):
    # Keep package consistency checks, actual legacy-style consumers and
    # the original exception policy. A new target invalidates the pending
    # query. Consume it before calling UNO, which may call us back.
    if text.count('mbIsOOoXML') != 4 or text.count('xSBDoc->getDocumentStorage()') != 1:
        raise ValueError('review legacy format consumers')
    text = once(text, '    bool mbIsOOoXML;', fields)
    setup = 'void SAL_CALL SvXMLImport::initialize( const uno::Sequence< uno::Any >& aArguments )\n{'
    text = once(text, setup, setup+'\n'+selection)
    start = text.index('    try\n',text.index('void SAL_CALL SvXMLImport::setTargetDocument('))
    end = text.index('    if (!mxEventListener.is())',start)
    probe = text[start:end]
    if not all(probe.count(token)==1 for token in (
            'getDocumentStorage()', 'GetXStorageFormat(xStor)', 'catch (uno::Exception const&)')):
        raise ValueError('unexpected XML format probe')
    text = text[:start]+bind+text[end:]
    result = '    return mpImpl->mbIsOOoXML;'
    text = once(text,result,'''    if (std::exchange(mpImpl->mbCheckFormat251, false))
    {
'''+indent(probe,'    ')+'    }\n'+result)
    text = auto_styles(import_resolvers(text))
    return once(text, '    mxModel.clear();', '    mpImpl->mbCheckFormat251 = false;\n    mxModel.clear();')


style = Path('xmloff/source/style/xmlstyle.cxx')
number = Path('xmloff/source/style/xmlnumfi.cxx')


def dispatch(text, helper):
    # The number helper's default case returns nullptr without inspecting
    # attributes. Fold its accepted tokens into the outer dispatcher before
    # requesting a number supplier. Refuse new or nontrivial token handlers.
    start = helper.index('    switch (nElement)', helper.index('SvXMLNumFmtHelper::CreateChildContext('))
    end = helper.index('    return new SvXMLNumFormatContext',start)
    cases = helper[start:end]
    labels = re.findall(r'^        case (XML_ELEMENT\(NUMBER, XML_\w+_STYLE\)):$', cases,re.M)
    if (len(labels)!=7 or len(set(labels))!=7 or cases.count('case ')!=7
            or cases.split('default:')[-1].splitlines()[-2:]!=['            return nullptr;', '    }']):
        raise ValueError('review number style elements')
    start = text.index('    if(GetImport().GetDataStylesImport())')
    end = text.index('        case XML_ELEMENT(STYLE, XML_STYLE):',start)
    if text[start:end].count('GetDataStylesImport()')!=2 or text[start:end].count('switch (nElement)')!=1:
        raise ValueError('review style import dispatch')
    return text[:start]+'''    switch (nElement)
    {
'''+''.join('        case '+label+':\n' for label in labels)+'''        {
            if (auto* formats251 = GetImport().GetDataStylesImport())
                pStyle = formats251->CreateChildContext(GetImport(), nElement, xAttrList, *this);
            break;
        }
'''+text[end:]


def apply(src, out, control=False, *, compact=False):
    # Full source and archive rebuilds already applied startup-tables.
    base = ((out if compact else src)/unit).read_text()
    if not compact:
        base = runpy.run_path(str(here.parent/'startup-tables.py'))['namespaces'](base)
    raw = (src/style).read_text()
    shapes = (src/shape).read_text()
    if not control:
        shapes = shape_styles(shapes)
        base = transform(base)
        raw = dispatch(raw,(src/number).read_text())
    for name, text in ((unit,base), (style,raw), (shape,shapes)):
        target = out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('w' if src==out or (compact and name==unit) else 'x') as stream:
            stream.write(text)


if __name__=='__main__':
    root = Path(sys.argv[1])
    apply(root,root,compact=True)
