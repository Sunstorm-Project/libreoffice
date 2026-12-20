"""Diagnostic overlay for Calc's input handler, retaining an eager comparison."""
from pathlib import Path as P
src=P('/src/sc/source')
objects=P('/tmp/check/workdir/LinkTarget/Library/libsclo.so.objectlist').read_text()
def change(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def emit(name,s):
    global objects
    out='formula-'+name.split('/')[-1]+'251'
    P(out+'.cxx').write_text('#include "formula-demand251.hxx"\n'+s)
    objects=change(objects,'/tmp/check/workdir/CxxObject/sc/source/'+name+'.o','/out/media251/'+out+'.o')
s=(src/'core/data/global.cxx').read_text()
s=change(s,'                pDesc->initArgumentInfo();\n                OUString aEntry = pDesc->getSignature();','''                if (deferSignatures251()) continue;
                pDesc->initArgumentInfo();
                OUString aEntry = pDesc->getSignature();''')
s=change(s,'    return currentInputHandlerFunctionNames;',r'''    if (traceSignatures251())
        std::fprintf(stderr,"formula251 names=%lu signatures=%lu\n",
            (unsigned long)currentInputHandlerFunctionNames.maFunctionData.size(),
            (unsigned long)currentInputHandlerFunctionNames.maFunctionDataPara.size());
    return currentInputHandlerFunctionNames;''')
import os
if os.getenv('GROWTH251')=='1':
    s='#include <dlfcn.h>\n'+s
    s=change(s,'    return currentInputHandlerFunctionNames;','''    if (traceSignatures251()) {
        static void* handle=dlopen(nullptr,RTLD_LAZY);
        auto dump=handle?reinterpret_cast<void(*)()>(dlsym(handle,"growth251_dump")):nullptr;
        if (dump) dump();
    }
    return currentInputHandlerFunctionNames;''')
emit('core/data/global',s)
s=(src/'ui/app/inputhdl.cxx').read_text()
s=change(s,'void ScInputHandler::ShowArgumentsTip( OUString& rSelText )\n{','''void ScInputHandler::ShowArgumentsTip( OUString& rSelText )
{
    // No opening parenthesis means no argument to describe.
    if (deferSignatures251() && rSelText.indexOf('(')<0) return;''')
s=change(s,'                    sal_Int32 nArgPos = aHelper.GetArgStart( rSelText, nNextFStart, 0 );','''                    // GetNextFunc filled aArgs using the preliminary parameter count.
                    // An add-in may only know the real count after initialization.
                    if (deferSignatures251()) {
                        auto before=ppFDesc->getParameterCount();
                        ppFDesc->initArgumentInfo();
                        auto after=ppFDesc->getParameterCount();
                        if (before!=after) {
                            aArgs.clear();
                            aHelper.GetArgStrings(aArgs,rSelText,nNextFStart,static_cast<sal_uInt16>(after));
                        }
                    }
                    sal_Int32 nArgPos = aHelper.GetArgStart( rSelText, nNextFStart, 0 );''')
s=change(s,'                    if (it != pFormulaDataPara->end())',r'''                    if (deferSignatures251() && it==pFormulaDataPara->end()) {
                        auto signature=ppFDesc->getSignature();
                        if (signature.startsWith(aFuncName)) {
                            pFormulaDataPara->insert(ScTypedStrData(signature,0.0,0.0,ScTypedStrData::Standard));
                            it=findText(*pFormulaDataPara,pFormulaDataPara->end(),aFuncName,aNew,false);
                            if (traceSignatures251())
                                std::fprintf(stderr,"formula251 signature generated count=%lu\n",
                                    (unsigned long)pFormulaDataPara->size());
                        }
                    }
                    if (it != pFormulaDataPara->end())''')
s=change(s,'            aTipStr.append(" : " + ppFDesc->getDescription());','''            if (deferSignatures251()) ppFDesc->initArgumentInfo();
            aTipStr.append(" : " + ppFDesc->getDescription());''')
# Formula entry needs the four committed common quote preferences. Asking
# for the global editor object constructs Writer's AutoFunction tree too.
# Keep the upstream replacement order, locale checks and edit history flags.
s=change(s,'#include <editeng/svxacorr.hxx>', '''#include <editeng/svxacorr.hxx>
#include <officecfg/Office/Common.hxx>
#include <sal/types.h>''')
s=change(s,'''            SvxAutoCorrect* pAuto = SvxAutoCorrCfg::Get().GetAutoCorrect();
            if ( pAuto )
            {''','''            {
                using Quotes251 = officecfg::Office::Common::AutoCorrect;''')
for side in ('Start','End'):
    for kind in ('Double','Single'):
        key=kind+'QuoteAt'+side
        s=change(s, 'pAuto->Get'+side+kind+'Quote()',
                 'sal::static_int_cast<sal_Unicode>(Quotes251::'+key+'::get().value_or(0))')
if os.getenv('SST251_CELL_SPELLING') == '1':
    import runpy
    spelling = runpy.run_path(str(P(__file__).with_name('calc-spelling251.py')))
    s = spelling['edit'](s)
    if os.getenv('SST251_LIVE_SPELLING') == '1':
        s = spelling['live'](s)
emit('ui/app/inputhdl',s)
P('formula-demand251.list').write_text(objects)
