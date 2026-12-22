# SPDX-License-Identifier: MPL-2.0
"""Defer English help from bundled Calc add-ins. Keep function lookup and calls intact."""
from pathlib import Path
import sys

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


def collection(text):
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
    marker = '// Only fixed-arity built-ins defer strings. Add-ins have their own providers.'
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
    header = once(header, marker, '    bool deferText251 = false;\n\n'+marker)
    (dest/'addincol.hxx').write_text(header)
    (dest/'addincol.cxx').write_text(collection((source/'sc/source/core/tool/addincol.cxx').read_text()))
    (dest/'funcdesc.cxx').write_text(descriptors((details/'funcdesc.cxx').read_text()))
    cell = (details/'cellsh1.cxx').read_text()
    cell = once(cell, '                        if (pDesc->nFIndex <= ocLastOpcodeId)\n                            pDesc->initArgumentInfo();',
                '                        if (!pDesc->bIncomplete)\n                            pDesc->initArgumentInfo();')
    (dest/'cellsh1.cxx').write_text(cell)


if __name__ == '__main__':
    generate(*map(Path, sys.argv[1:]))
