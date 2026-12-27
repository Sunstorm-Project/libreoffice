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
    # The lookup used for individual help requests already requires sorted keys.
    # Keep lower_bound's first match even for an empty or suppressed first row.
    start = src.index('    // Browse for all possible OpCodes.')
    end = src.index('        {\n            pDesc = new ScFuncDesc;', start)
    if src[start:end].count('std::lower_bound(') != 1:
        raise ValueError('unexpected built-in catalogue walk')
    src = once(src, src[start:end], """    // Iterate the sorted built-in catalogue once.
    for (const auto& entry : aDescs)
    {
        const ScFuncDescCore* pEntry = &entry;
        const sal_uInt16 i = entry.nOpCode;
        if (pEntry != std::begin(aDescs) && (pEntry - 1)->nOpCode == i)
            continue;
        if (i <= ocLastOpcodeId && pEntry->pResource)
""")
    marker = 'ScFunctionList::ScFunctionList( bool bEnglishFunctionNames )'
    src = once(src, marker, 'static const auto& functionTable251()\n{\n' + table + r'''    return aDescs;
}

// Add-ins have their own providers.
// Publish the descriptor after all translations succeed, so errors can retry.
static void ensureText251(const ScFuncDesc& desc)
{
    if (desc.mxFuncDesc || !desc.mxFuncName || desc.nFIndex > ocLastOpcodeId)
        return;
    const auto& entries = functionTable251();
    const auto* end = std::end(entries);
    const auto* item = std::lower_bound(std::begin(entries), end, desc.nFIndex,
        [](const ScFuncDescCore& entry, sal_uInt16 key) { return entry.nOpCode < key; });
    if (item == end || item->nOpCode != desc.nFIndex || !item->pResource
            || item->nArgs != desc.nArgCount)
        throw std::logic_error("missing Calc builtin resource");
    // The encoded arity includes a sentinel for one or two repeating slots.
    // Deferred descriptors still have their original variable argument offset.
    const size_t count = desc.nVarArgsStart
        + (desc.nArgCount >= PAIRED_VAR_ARGS ? 2 : desc.nArgCount >= VAR_ARGS ? 1 : 0);
    if (count > std::size(item->aOptionalArgs) || !item->nResourceLen)
        throw std::logic_error("invalid Calc builtin resource");
    OUString description = ScResId(item->pResource[0]);
    std::vector<OUString> names(count), descriptions(count);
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
    src = once(src, marker, '''    // Upstream can move nVarArgsStart when an optional trailing translation
    // is empty. Keep those entries eager for readers of the raw metadata.
    if (!nVarArgsSet || std::none_of(rEntry.aOptionalArgs, rEntry.aOptionalArgs + nArgs,
                                    [](auto flag) { return flag != 0; }))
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
