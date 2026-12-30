# SPDX-License-Identifier: MPL-2.0
"""Defer Calc builtin descriptors until a request needs more than the name."""
from pathlib import Path

here = Path(__file__).resolve().parent
declaration = '''__attribute__((visibility("hidden")))
const OUString* scName251(const ScFunctionList&, sal_uInt32, sal_uInt16*);

'''


def once(s, old, new):
    if s.count(old)!=1:
        raise ValueError('review Calc catalogue near '+old[:80])
    return s.replace(old,new)


def catalogue(s):
    # The upstream help constants are constexpr OUStrings. Store their
    # static payload without constructing or destroying hundreds of copies.
    # A non-constant resource must fail compilation, never dangle at runtime.
    marker = 'struct ScFuncDescCore\n{'
    s = once(s,marker,'''struct StaticHelp251
{
    rtl_uString* value;
    constexpr StaticHelp251(const OUString& help) : value(help.pData) {}
    operator OUString() const { return OUString(value); }
};

'''+marker)
    s = once(s,'    OUString pHelpId;', '    StaticHelp251 pHelpId;')
    s = once(s,'    static const ScFuncDescCore aDescs[] =',
             '    static constexpr ScFuncDescCore aDescs[] =')
    # Leave variable argument resources with optional slots eager where
    # translated parameter strings may adjust the repeat boundary.
    decl = 'static void ScFuncRes(const ScFuncDescCore &rEntry, ScFuncDesc*, bool& rbSuppressed);'
    s = once(s,decl,decl[:-2]+', const OUString*);')
    definition = 'static void ScFuncRes(const ScFuncDescCore &rEntry, ScFuncDesc* pDesc, bool& rbSuppressed)'
    s = once(s,definition,definition[:-1]+', const OUString* name251)')
    native = 'ScCompiler::GetNativeSymbol(static_cast<OpCode>(nOpCode))'
    s = once(s,native,'name251 ? *name251 : '+native)
    marker = 'ScFunctionList::ScFunctionList( bool bEnglishFunctionNames )'
    s = once(s,marker,declaration+(here/'calc-names251.inc').read_text()+'\n'+marker)
    marker = '    ::std::vector<const ScFuncDesc*> tmpFuncVector;'
    s = once(s,marker,marker+'''
    auto names251 = std::make_unique<Builtins251>(this);
    tmpFuncVector.reserve(std::size(aDescs));''')
    begin = s.index('            pDesc = new ScFuncDesc;',s.index('    // Iterate the sorted built-in catalogue once.'))
    end = s.index('        }\n    }\n\n    // legacy binary AddIn functions',begin)
    if s[begin:end].count('ScFuncRes(*pEntry, pDesc, bSuppressed);')!=1 or 'rbSuppressed = ((nFunctionFlags & 1) != 0);' not in s:
        raise ValueError('review Calc suppression and resource handling')
    s = s[:begin]+'''            if (entry.nFunctionFlags & 1)
                continue;
            names251->slots.push_back({pEntry,ScCompiler::GetNativeSymbol(static_cast<OpCode>(i)),{}});
            tmpFuncVector.push_back(nullptr);
            if (entry.nArgs >= VAR_ARGS && std::any_of(std::begin(entry.aOptionalArgs),
                    std::end(entry.aOptionalArgs), [](auto flag) { return flag != 0; }))
                names251->get(names251->slots.size()-1);
'''+s[end:]
    marker = '    aFunctionList.swap(tmpFuncVector);'
    s = once(s,marker,marker+'''
    names251->next = Builtins251::head;
    Builtins251::head = names251.release();''')
    s = once(s,'''    const ScFuncDesc* pDesc = First();
    while (pDesc)
    {
        delete pDesc;
        pDesc = Next();
    }''','''    Builtins251::retire(this);
    for (const auto* desc : aFunctionList)
        delete desc;''')
    if s.count('pDesc = *aFunctionListIter;')!=2:
        raise ValueError('review Calc list traversal')
    s = s.replace('pDesc = *aFunctionListIter;', 'pDesc = GetFunction(aFunctionListIter - aFunctionList.begin());')
    return once(s,'        pDesc = aFunctionList.at(nIndex);','''    {
        pDesc = aFunctionList.at(nIndex);
        if (!pDesc)
            pDesc = Builtins251::link(this)->get(nIndex);
    }''')


def alphabet(s):
    marker = 'const InputHandlerFunctionNames& ScGlobal::GetInputHandlerFunctionNames()'
    s = once(s,marker,declaration+marker)
    s = once(s,'''            const ScFuncDesc* pDesc = pFuncList->GetFunction( i );
            if ( pDesc->mxFuncName )
            {
                const auto& name = *pDesc->mxFuncName;''','''            if (const auto* spelling = scName251(*pFuncList,i,nullptr))
            {
                const auto& name = *spelling;''')
    return once(s, '                if (sparse)\n                    continue;', '''                if (sparse)
                    continue;
                const ScFuncDesc* pDesc = pFuncList->GetFunction(i);''')


def addin_updates(s):
    marker = 'static void lcl_UpdateFunctionList('
    s = once(s,marker,declaration+marker)
    return once(s,'''        const ScFuncDesc* pDesc = rFunctionList.GetFunction( nPos );
        if ( pDesc && pDesc->mxFuncName && *pDesc->mxFuncName == aCompare )
        {''','''        const auto* name251 = scName251(rFunctionList,nPos,nullptr);
        if (name251 && *name251 == aCompare)
        {
            const ScFuncDesc* pDesc = rFunctionList.GetFunction(nPos);''')


def input_handler(s, src):
    start = s.index('    ::std::vector<sal_Unicode> aTemp { c };')
    end = s.index('    return true;',start)
    if (s[start:end].count('aTemp.push_back( c );')!=1
            or s[start:end].count('aResult += OUStringChar( *rIt++ );')!=1):
        raise ValueError('review function prefix scan')
    s = once(s,s[start:end],'''    while (nPos > 0 && maFormulaChar.find(aStart[nPos-1]) != maFormulaChar.end())
        --nPos;
    aResult = aStart.copy(nPos);

''')
    marker = 'void ScInputHandler::GetFormulaData()'
    s = once(s,marker,declaration+marker)
    s = once(s,'''            const ScFuncDesc* pDesc = pFuncList->GetFunction(j);
            if (pDesc->nFIndex == nId && pDesc->mxFuncName)
            {
                const OUString aEntry = *pDesc->mxFuncName + aParenthesesReplacement;;''','''            sal_uInt16 id251 = 0;
            const auto* name251 = scName251(*pFuncList,j,&id251);
            if (name251 && id251 == nId)
            {
                const OUString aEntry = *name251 + aParenthesesReplacement;''')
    s = once(s,'''        const auto* desc = functions.GetFunction(i);
        if (!desc->mxFuncName || (!marked && !match.isMatch(prefix, *desc->mxFuncName)))
            continue;
        OUString entry = *desc->mxFuncName + marker;''','''        const auto* name = scName251(functions,i,nullptr);
        if (!name || (!marked && !match.isMatch(prefix, *name)))
            continue;
        OUString entry = *name + marker;''')
    helper = (src/'formula/source/ui/dlg/FormulaHelper.cxx').read_text()
    for marker in ('pCurrent->getFunctionName().equalsIgnoreAsciiCase(aFname)',
                   "return c == '.' || c == '_';", "bFound = rFormula[nParPos] == '(';"):
        if marker not in helper:
            raise ValueError('review function parser and category priority')
    marker = 'void ScInputHandler::ShowFuncList('
    s = once(s,marker,(here/'calc-tip251.inc').read_text()+'\n'+marker)
    marker = '    FormulaHelper aHelper(ScGlobal::GetStarCalcFunctionMgr());\n    sal_Int32 nNextFStart = 0;'
    start = s.index(marker)
    end = s.index('    ShowTip( aTipStr.makeStringAndClear() );',start)
    from textwrap import dedent, indent
    # A missing or broken provider must not escape the UI event loop.
    # Report the original error and leave the descriptor retryable.
    lookup = '''    if (!deferSignatures251() || !simpleTip251(aDescFuncNameStr, aTipStr))
    {
'''+indent(s[start:end],'    ')+'''    }
'''
    def guarded(block, pad):
        return indent('''try
{
'''+indent(block,'    ')+'''}
catch (const css::uno::Exception& error)
{
    if (!deferSignatures251())
        throw;
    ShowTip(ScGlobal::GetErrorString(FormulaError::NoName) + " " + error.Message);
    return;
}
''',pad)
    s = s[:start]+guarded(dedent(lookup),'    ')+s[end:]
    pos = s.index('void ScInputHandler::ShowArgumentsTip(')
    stop = s.index('\n}',pos)
    body = s[pos:stop]
    marker = '                        ppFDesc->initArgumentInfo();\n'
    return s[:pos]+once(body,marker,guarded(marker.lstrip(),' '*24))+s[stop:]
