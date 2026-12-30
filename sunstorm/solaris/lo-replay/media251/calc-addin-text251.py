# SPDX-License-Identifier: MPL-2.0
"""List bundled Calc add-ins without instantiating the providers."""
from pathlib import Path
import sys
import runpy

here = Path(__file__).resolve().parent


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review Calc add-in source: '+old[:72])
    return text.replace(old, new)


def guard(text, start, end, condition):
    a = text.index(start)
    b = text.index(end, a)
    body = text[a:b].rstrip()
    indent = start[:len(start)-len(start.lstrip())]
    return once(text, body, indent + 'if (' + condition + ')\n' + indent + '{\n' +
                '\n'.join('    '+s if s else s for s in body.splitlines()) + '\n' + indent + '}')


def collection(text, source):
    # Retain the original ordering and hash tables for dynamic providers.
    begin = text.index('    sal_Int32 nOld = nFuncCount;', text.index('void ScUnoAddInCollection::ReadFromAddIn('))
    end = text.index('    const uno::Reference<reflection::XIdlMethod>* pArray', begin)
    grow = text[begin:end]
    text = once(text, grow, '    sal_Int32 nOld = nFuncCount;\n    append251(nNewCount);\n\n')
    start = 'void ScUnoAddInCollection::ReadFromAddIn('
    catalog = runpy.run_path(str(here/'calc-catalog251.py'))['generate'](source)
    text = once(text, start, 'void ScUnoAddInCollection::append251(sal_Int32 nNewCount)\n{\n'
                + grow.rstrip() + '\n}\n\n' + catalog + '\n' + start)
    marker = '                            xInterface = xCFac->createInstanceWithContext(xCtx);'
    text = once(text, marker, '''                            if (catalog251(xCFac))
                                continue;
''' + marker)
    marker = '        //  read sequence of compatibility names on demand'
    text = once(text, marker, marker+"""
        if (provider251)
        {
            aliases251();
            return maCompNames;
        }""")
    text = once(text, '        if ( bComplete && !pFuncData->GetFunction().is() )', '''
        if (bComplete && pFuncData->provider251)
        {
            try { pFuncData->resolve251(); }
            catch (const uno::Exception& e)
            {
                SAL_WARN("sc", "Cannot bind " << rName << ": " << e.Message);
                return nullptr;
            }
        }
        else if ( bComplete && !pFuncData->GetFunction().is() )''')
    text = once(text, 'bool bIncomplete = !rFuncData.GetFunction().is();',
                'bool bIncomplete = !rFuncData.deferText251 && !rFuncData.GetFunction().is();')
    marker = '    OUString aServiceName( xName->getServiceName() );'
    text = once(text, marker, marker + '''
    // ReadFromAddIn leaves the provider in en-US after collecting names.
    // Only defer where that is already the requested UI locale.
    bool deferText251 = false;
    if (Application::GetSettings().GetUILanguageTag().getLanguageType() == LANGUAGE_ENGLISH_US
        && (aServiceName == "com.sun.star.sheet.addin.Analysis"
            || aServiceName == "com.sun.star.sheet.addin.DateFunctions"
            || aServiceName == "com.sun.star.sheet.addin.PricingFunctions"))
    {
        uno::Reference<lang::XServiceInfo> info(xInterface, uno::UNO_QUERY);
        deferText251 = info.is() && info->getImplementationName() == aServiceName + "Impl";
    }''')
    text = guard(text, '                    try\n                    {\n                        aDescription = xAddIn->',
                 '                    std::unique_ptr<ScAddInArgDesc[]>', '!deferText251')
    text = once(text, '                                OUString aArgName;\n                                try',
                '                                OUString aArgName, aArgDesc;\n                                try')
    text = once(text, '                                OUString aArgDesc;\n                                try',
                '                                try')
    text = guard(text, '                                try\n                                {\n                                    aArgName = xAddIn->',
                 '                                bool bOptional', '!deferText251')
    marker = '                    ScUnoAddInFuncData* pData = ppFuncData[nFuncPos+nOld].get();'
    text = once(text, marker, marker+'\n                    pData->deferText251 = deferText251;')
    # The descriptor is assigned a function ID before being filled. Clear
    # normally resets that ID to zero, which also breaks later MRU lookup.
    text = once(text, '    rDesc.Clear();', '''    const auto index251 = rDesc.nFIndex;
    rDesc.Clear();
    rDesc.nFIndex = index251;''')
    text = guard(text, '    OUString aDesc = rFuncData.GetDescription();',
                 '    // AddInArgumentType_CALLER', '!rFuncData.deferText251')
    text = guard(text, '        rDesc.maDefArgNames.clear();', '        rDesc.pDefArgFlags', '!rFuncData.deferText251')
    text = once(text, '            rDesc.pDefArgFlags[nArg].bOptional = pArgs[nArg].bOptional;\n', '')
    text = guard(text, '            rDesc.maDefArgNames[nArg] = pArgs[nArg].aName;',
                 '            //  last argument repeated', '!rFuncData.deferText251')
    text = once(text, '            //  last argument repeated?',
                '            rDesc.pDefArgFlags[nArg].bOptional = pArgs[nArg].bOptional;\n            //  last argument repeated?')
    return text


def descriptors(text):
    marker = '// Add-ins have their own providers.'
    text = once(text, marker, (here/'calc-addin-text251.inc').read_text())
    marker = '    if (desc.mxFuncDesc || !desc.mxFuncName || desc.nFIndex > ocLastOpcodeId'
    text = once(text, marker, '''    if (!desc.mxFuncDesc && desc.mxFuncName && desc.nFIndex > ocLastOpcodeId)
    {
        addInText251(desc);
        return;
    }
''' + marker)
    return '#include <com/sun/star/sheet/XAddIn.hpp>\n#include <com/sun/star/reflection/XIdlMethod.hpp>\n'+text


def generate(source, details, dest):
    dest.mkdir()
    header = (source/'sc/inc/addincol.hxx').read_text()
    marker = '                ScUnoAddInFuncData( const OUString& rNam,'
    header = once(header, marker, '''    bool deferText251 = false;
    sal_uInt16 slot251 = 0, alias251 = 0;
    std::shared_ptr<ScAddInProvider251> provider251;
    const css::uno::Any& help251(OUString& method) const;
    void resolve251() const;
    void aliases251() const;

'''+marker)
    header = once(header, 'class ScFuncDesc;', '''namespace com::sun::star::lang { class XSingleComponentFactory; }
struct ScAddInProvider251;
class ScFuncDesc;''')
    header = once(header, '    void        ReadConfiguration();', '''    void        ReadConfiguration();
    void append251(sal_Int32);
    bool catalog251(const css::uno::Reference<css::lang::XSingleComponentFactory>&);''')
    (dest/'addincol.hxx').write_text(header)
    names = runpy.run_path(str(here/'calc-names251.py'))
    collected = collection((source/'sc/source/core/tool/addincol.cxx').read_text(), source)
    (dest/'addincol.cxx').write_text(names['addin_updates'](collected))
    # Archived controls can predate the current built-in resource adapter.
    transform = runpy.run_path(str(here/'calc-function-text251.py'))['transform']
    builtin = transform((source/'sc/source/core/data/funcdesc.cxx').read_text())
    resources = runpy.run_path(str(here/'calc-resources251.py'))
    (dest/'funcdesc.cxx').write_text(resources['apply'](names['catalogue'](descriptors(builtin)),source))
    cell = (details/'cellsh1.cxx').read_text()
    cell = once(cell, '                        if (pDesc->nFIndex <= ocLastOpcodeId)\n                            pDesc->initArgumentInfo();',
                '                        if (!pDesc->bIncomplete)\n                            pDesc->initArgumentInfo();')
    (dest/'cellsh1.cxx').write_text(cell)


if __name__ == '__main__':
    generate(*map(Path, sys.argv[1:]))
