"""Keep only matching built-in function names in desktop Calc edit sessions."""
from pathlib import Path
import re
import sys


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(before)
    return text.replace(before, after)


def adapt(text, source):
    doc = (source/'sc/source/core/data/documen3.cxx').read_text()
    body = doc.split('void ScDocument::GetFormulaEntries(',1)[1].split('\n}',1)[0]
    if set(re.findall(r'ScTypedStrData::(\w+)',body)) != {'Name','DbName','Header'}:
        raise ValueError('check document suggestion types')
    if body.count('rStrings.insert(') != 3:
        raise ValueError('check document suggestion insertion')
    # LOK also needs random access by index in the complete function list.
    marker = '    *pFormulaData     = rFunctionNames.maFunctionData;'
    text = once(text, marker, '''    if (comphelper::LibreOfficeKit::isActive())
        *pFormulaData = rFunctionNames.maFunctionData;''')
    marker = 'void ScInputHandler::UseFormulaData()'
    text = once(text, marker, r'''// Shared names are sorted. The handler owns its MRU entries and document
// names, and only the matching standard entries for the current search.
// Never retain pointers into a global catalogue across locale changes.
static void matchFunctions251(ScTypedCaseStrSet& local, const ScTypedCaseStrSet& shared,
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
    for (const auto& item : shared)
    {
        if (!match.isMatch(prefix, item.GetString()))
            continue;
        if (local.find(ScTypedStrData(item.GetString(), 0.0, 0.0, ScTypedStrData::MRU))
                == local.end())
            local.insert(pos, item);
    }
}

''' + marker)
    marker = '        miAutoPosFormula = findTextAll(*pFormulaData, miAutoPosFormula, aText, aNewVec, false);'
    text = once(text, marker, '''        if (!comphelper::LibreOfficeKit::isActive())
            matchFunctions251(*pFormulaData, ScGlobal::GetInputHandlerFunctionNames().maFunctionData, aText);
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
