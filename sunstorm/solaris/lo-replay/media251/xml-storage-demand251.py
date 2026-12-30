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
    if not control:
        base = transform(base)
        raw = dispatch(raw,(src/number).read_text())
    for name, text in ((unit,base), (style,raw)):
        target = out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('w' if src==out or (compact and name==unit) else 'x') as stream:
            stream.write(text)


if __name__=='__main__':
    root = Path(sys.argv[1])
    apply(root,root,compact=True)
