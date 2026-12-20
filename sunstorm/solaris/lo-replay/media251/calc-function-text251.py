"""Adapt Calc's built-in function catalogue without changing descriptor layout."""
from pathlib import Path
import sys


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError(old)
    return src.replace(old, new)


def transform(src):
    # Keep the static table local and share the same array by reference.
    start = src.index('    // See ScFuncDescCore definition')
    end = src.index('    ScFuncDesc* pDesc = nullptr;', start)
    table = src[start:end]
    src = once(src, table, '    const auto& aDescs = functionTable251();\n')
    marker = 'ScFunctionList::ScFunctionList( bool bEnglishFunctionNames )'
    src = once(src, marker, 'static const auto& functionTable251()\n{\n' + table + r'''    return aDescs;
}

// Only fixed-arity built-ins defer strings. Add-ins have their own providers.
// Publish the descriptor after all translations succeed, so errors can retry.
static void ensureText251(const ScFuncDesc& desc)
{
    if (desc.mxFuncDesc || !desc.mxFuncName || desc.nFIndex > ocLastOpcodeId
            || desc.nArgCount >= VAR_ARGS)
        return;
    const auto& entries = functionTable251();
    const auto* end = std::end(entries);
    const auto* item = std::lower_bound(std::begin(entries), end, desc.nFIndex,
        [](const ScFuncDescCore& entry, sal_uInt16 key) { return entry.nOpCode < key; });
    if (item == end || item->nOpCode != desc.nFIndex || !item->pResource
            || item->nArgs != desc.nArgCount)
        throw std::logic_error("missing Calc builtin resource");
    OUString description = ScResId(item->pResource[0]);
    std::vector<OUString> names(desc.nArgCount), descriptions(desc.nArgCount);
    for (size_t i = 0; i < names.size(); ++i)
    {
        const size_t index = 2*i + 1;
        if (index < item->nResourceLen)
            names[i] = ScResId(item->pResource[index]);
        if (index + 1 < item->nResourceLen)
            descriptions[i] = ScResId(item->pResource[index + 1]);
    }
    auto& target = const_cast<ScFuncDesc&>(desc);
    target.maDefArgNames.swap(names);
    target.maDefArgDescs.swap(descriptions);
    target.mxFuncDesc = std::move(description);
}

''' + marker)
    marker = 'ScFuncDesc::ScFuncDesc() :'
    src = once(src, marker, 'static void ensureText251(const ScFuncDesc&);\n\n'+marker)
    for name in ('GetParamList()', 'getDescription()', 'initArgumentInfo() ',
                 'getParameterName(sal_uInt32 _nPos)', 'getParameterDescription(sal_uInt32 _nPos)'):
        marker = 'ScFuncDesc::'+name+' const\n{'
        src = once(src, marker, marker+'\n    ensureText251(*this);')
    marker = '    pDesc->mxFuncDesc = ScResId(rEntry.pResource[0]);'
    src = once(src, marker, '''    if (!nVarArgsSet)
        return;
''' + marker)
    return '#include <stdexcept>\n'+src


def generate(root, operations, dest):
    dest.mkdir()
    base = root/'sc/source'
    src = (base/'core/data/funcdesc.cxx').read_text()
    (dest/'funcdesc.cxx').write_text(transform(src))
    # The cell shell accesses names directly when inserting a function.
    shell = (operations/'sc/source/ui/view/cellsh1.cxx').read_text()
    marker = '                        aFirstArgStr = pDesc->maDefArgNames[0];'
    shell = once(shell, marker, '''                        if (pDesc->nFIndex <= ocLastOpcodeId)
                            pDesc->initArgumentInfo();
''' + marker)
    (dest/'cellsh1.cxx').write_text(shell)
    for unit, call, use in [('formdlg/dwfunctr','pDesc->initArgumentInfo();','*pDesc->mxFuncDesc'),
                            ('unoobj/appluno','rDesc.initArgumentInfo();','if (rDesc.mxFuncDesc)')]:
        text = (base/('ui/'+unit+'.cxx')).read_text()
        if not 0 < text.index(use)-text.index(call) < 1200:
            raise ValueError(unit)


if __name__ == '__main__':
    generate(*map(Path, sys.argv[1:]))
