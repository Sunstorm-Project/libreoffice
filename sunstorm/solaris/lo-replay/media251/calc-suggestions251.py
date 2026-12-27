"""Keep only matching built-in function names in desktop Calc edit sessions."""
from pathlib import Path
import re
import sys


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(before)
    return text.replace(before, after)


def alphabet(text):
    for cache in ('xStarCalcFunctionList', 'xStarCalcFunctionMgr'):
        text = once(text, '        return '+cache+'[lang].get();', '        return list->second.get();')
    text = once(text, """    xStarCalcFunctionList.emplace(
        lang, new ScFunctionList(mod->GetFormulaOptions().GetUseEnglishFuncName()));
    return xStarCalcFunctionList[lang].get();""",
                """    return xStarCalcFunctionList.emplace(lang, std::make_unique<ScFunctionList>(
        mod->GetFormulaOptions().GetUseEnglishFuncName())).first->second.get();""")
    text = once(text, """    xStarCalcFunctionMgr.emplace(lang, new ScFunctionMgr);

    return xStarCalcFunctionMgr[lang].get();""",
                """    return xStarCalcFunctionMgr.emplace(lang, std::make_unique<ScFunctionMgr>()).first->second.get();""")
    text = once(text, """    if (maInputHandlerFunctionNames.find(lang) == maInputHandlerFunctionNames.end())
    {
        maInputHandlerFunctionNames.emplace(lang, InputHandlerFunctionNames());
    }

    InputHandlerFunctionNames& currentInputHandlerFunctionNames = maInputHandlerFunctionNames[lang];""",
                """    auto& currentInputHandlerFunctionNames = maInputHandlerFunctionNames.try_emplace(lang).first->second;""")
    text = once(text, """        const CharClass* pCharClass = (pFuncList->IsEnglishFunctionNames()
                ? ScCompiler::GetCharClassEnglish()
                : ScCompiler::GetCharClassLocalized());""",
                """        const CharClass* pCharClass = nullptr;
        bool seen[128] = {};""")
    text = once(text, '                OUString aFuncName(pCharClass->uppercase(*(pDesc->mxFuncName)));',
                """                const auto& name = *pDesc->mxFuncName;
                bool canonical = true;
                for (sal_Int32 j = 0; j < name.getLength(); ++j)
                {
                    const auto c = name[j];
                    if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '.' || c == '_'))
                    {
                        canonical = false;
                        break;
                    }
                }
                OUString converted;
                if (!canonical)
                {
                    if (!pCharClass)
                        pCharClass = pFuncList->IsEnglishFunctionNames()
                            ? ScCompiler::GetCharClassEnglish() : ScCompiler::GetCharClassLocalized();
                    converted = pCharClass->uppercase(name);
                }
                const auto& aFuncName = canonical ? name : converted;""")
    # Commit only a complete alphabet. The existing locale map and reset
    # path own its lifetime. The full index is still required for LOK.
    text = once(text, """    if (currentInputHandlerFunctionNames.maFunctionData.empty())
    {
        const OUString aParenthesesReplacement( cParenthesesReplacement);""",
                """    const bool sparse = deferSignatures251();
    if (sparse ? currentInputHandlerFunctionNames.maFunctionChar.empty()
               : currentInputHandlerFunctionNames.maFunctionData.empty())
    {
        decltype(currentInputHandlerFunctionNames.maFunctionChar) alphabet;
        const OUString aParenthesesReplacement( cParenthesesReplacement);""")
    text = once(text, '                if (deferSignatures251()) continue;\n', '')
    text = once(text, '                    currentInputHandlerFunctionNames.maFunctionChar.insert(aFuncName[j]);',
                """                {
                    const unsigned key = aFuncName[j];
                    if (key < 128)
                    {
                        if (seen[key])
                            continue;
                        seen[key] = true;
                    }
                    alphabet.insert(aFuncName[j]);
                }
                if (sparse)
                    continue;""")
    return once(text, '    }\n    if (traceSignatures251())', """        currentInputHandlerFunctionNames.maFunctionChar.swap(alphabet);
    }
    if (traceSignatures251())""")


def adapt(text, source):
    doc = (source/'sc/source/core/data/documen3.cxx').read_text()
    body = doc.split('void ScDocument::GetFormulaEntries(',1)[1].split('\n}',1)[0]
    if set(re.findall(r'ScTypedStrData::(\w+)',body)) != {'Name','DbName','Header'}:
        raise ValueError('check document suggestion types')
    if body.count('rStrings.insert(') != 3:
        raise ValueError('check document suggestion insertion')
    marker = '    *pFormulaData     = rFunctionNames.maFunctionData;'
    text = once(text, marker, """    if (!deferSignatures251())
        *pFormulaData = rFunctionNames.maFunctionData;""")
    marker = 'void ScInputHandler::UseFormulaData()'
    text = once(text, marker, r'''// Query current descriptors each time. Locale changes can invalidate them.
static void matchFunctions251(ScTypedCaseStrSet& local, const ScFunctionList& functions,
                              const OUString& prefix)
{
    static_assert(ScTypedStrData::MRU < ScTypedStrData::Standard
                  && ScTypedStrData::Standard < ScTypedStrData::Name
                  && ScTypedStrData::Standard < ScTypedStrData::DbName
                  && ScTypedStrData::Standard < ScTypedStrData::Header);
    auto pos = local.begin();
    while (pos != local.end() && pos->GetStringType() == ScTypedStrData::MRU)
        ++pos;
    while (pos != local.end() && pos->GetStringType() == ScTypedStrData::Standard)
        pos = local.erase(pos);
    auto& match = ScGlobal::GetTransliteration();
    const OUString marker(cParenthesesReplacement);
    const bool marked = prefix.indexOf(cParenthesesReplacement) >= 0;
    const auto count = functions.GetCount();
    for (sal_uInt32 i = 0; i < count; ++i)
    {
        const auto* desc = functions.GetFunction(i);
        if (!desc->mxFuncName || (!marked && !match.isMatch(prefix, *desc->mxFuncName)))
            continue;
        OUString entry = *desc->mxFuncName + marker;
        if (marked && !match.isMatch(prefix, entry))
            continue;
        if (local.find(ScTypedStrData(entry, 0.0, 0.0, ScTypedStrData::MRU)) == local.end())
            local.emplace(std::move(entry), 0.0, 0.0, ScTypedStrData::Standard);
    }
}

''' + marker)
    marker = '        miAutoPosFormula = findTextAll(*pFormulaData, miAutoPosFormula, aText, aNewVec, false);'
    text = once(text, marker, '''        if (deferSignatures251())
            matchFunctions251(*pFormulaData, *ScGlobal::GetStarCalcFunctionList(), aText);
''' + marker)
    marker = '        bFormulaMode = false;'
    if text.count(marker) != 4:
        raise ValueError('check formula exit paths')
    return re.sub(r'^( +)bFormulaMode = false;$', lambda m: '\n'.join(
        m[1]+s for s in ['bFormulaMode = false;', 'if (!comphelper::LibreOfficeKit::isActive())',
        '{', '    miAutoPosFormula = {};', '    pFormulaData.reset();',
        '    pFormulaDataPara.reset();', '    maFormulaChar.clear();', '}']), text, flags=re.M)


if __name__ == '__main__':
    original, source, out = map(Path,sys.argv[1:])
    out.write_text(adapt(original.read_text(), source))
