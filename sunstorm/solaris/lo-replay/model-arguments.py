# SPDX-License-Identifier: MPL-2.0
"""Keep common XModel3 queries proportional to the requested document properties."""
from hashlib import sha256
from pathlib import Path
import re
import sys

unit = Path('sfx2/source/doc/sfxbasemodel.cxx')
media = Path('sfx2/source/appl/appuno.cxx')
fields = ('LockEditDoc', 'LockContentExtraction', 'LockExport', 'LockPrint', 'LockSave',
          'Hidden', 'Preview', 'ViewOnly', 'PluginMode', 'DocumentTitle',
          'NoAutoSave')


def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review XModel3 arguments: '+old[:70])
    return text.replace(old, new)


def selected(source):
    # Use only extra properties with a direct typed read and no alternate
    # formal conversion. Keep slot-dependent fields such as FilterName in
    # the ordinary TransformItems path.
    out = source.split('comphelper::SequenceAsHashMap TransformItems(')[1]
    formal = source.split('constexpr SfxFormalArgument aFormalArgs[] = {')[1].split('};')[0]
    result = []
    for key in fields:
        literal = 'u"'+key+'"_ustr'
        if (literal in formal or source.count('constexpr OUString s'+key+' = '+literal+';') != 1
                or out.count('aSequ[s'+key+']') != 1):
            raise ValueError('review descriptor '+key)
        pattern = (r'if \( const (Sfx\w+Item) \*pItem = rSet.GetItemIfSet\( (SID_\w+), false\) \)\s*'
                   r'\{\s*aSequ\[s'+key+r'\] <<= ([^;]+?) *;\s*\}')
        (type_name, slot, expr), = re.findall(pattern, out)
        expected = 'SfxUInt16Item' if key == 'PluginMode' else (
            'SfxStringItem' if key == 'DocumentTitle' else 'SfxBoolItem')
        if (type_name != expected or expr != ('static_cast<sal_Int16>(pItem->GetValue())'
                if key == 'PluginMode' else 'pItem->GetValue()') or
                'rSet.GetItemState( '+slot+' ) == SfxItemState::SET' not in out):
            raise ValueError('review item '+key)
        result.append('''    if (name == "'''+key+'''")
    {
        if (const '''+type_name+'''* pItem = rSet.GetItemIfSet('''+slot+''', false))
            value <<= '''+expr+''';
        return true;
    }
''')
    return '''// These direct fields have the same types and parent lookup rules as
// TransformItems. Absence, false and an empty string are distinct values.
static bool readArgument251(const SfxItemSet& rSet, const OUString& name, Any& value)
{
'''+''.join(result)+'''    return false;
}

static bool selectedArguments251(const SfxItemSet& items, const Sequence<OUString>& names,
                                 Sequence<beans::PropertyValue>& result)
{
    // The command and controller callers request one or two fields.
    if (names.getLength() > 2 || !names.hasElements())
        return false;
    const SfxSlot* slot = SFX_SLOTPOOL().GetSlot(SID_OPENDOC);
    if (!slot || !slot->IsMode(SfxSlotMode::METHOD))
        return false;
    const bool pair = names.getLength() == 2 && names[0] != names[1];
    Any values[2];
    if (!readArgument251(items, names[0], values[0])
        || (pair && !readArgument251(items, names[1], values[1])))
        return false;
    const sal_Int32 count = values[0].hasValue() + values[1].hasValue();
    if (count)
    {
        result.realloc(count);
        auto dest = result.getArray();
        for (sal_Int32 i = 0; i < (pair ? 2 : 1); ++i)
            if (values[i].hasValue())
            {
                dest->Name = names[i];
                dest->Value = std::move(values[i]);
                ++dest;
            }
    }
    return true;
}

'''


def transform(model, source):
    model = one(model, '#include <svl/itemset.hxx>',
                '#include <svl/itemset.hxx>\n#include <svl/intitem.hxx>\n#include <sfx2/msg.hxx>')
    start = 'Sequence< beans::PropertyValue > SAL_CALL SfxBaseModel::getArgs2('
    pos = model.index(start)
    method = model[pos:model.index('\n}', pos)+2]
    if sha256(method.encode()).hexdigest() != 'ddf277f59e5916a44a1b15301da0335c7b9b50a55ab2e1396cafb21bd98b986b':
        raise ValueError('review XModel3 argument handling before replacing the cache loops')
    model = one(model, start, selected(source)+start)
    a = model.index('    std::set<std::u16string_view> requestedArgs;', model.index(start))
    b = model.index('        if (requestedArgs.empty() ||', a)
    old = model[a:b]
    model = one(model, old, '''    if ( m_pData->m_pObjectShell.is() )
    {
        const auto& items = m_pData->m_pObjectShell->GetMedium()->GetItemSet();
        const bool all = !requestedArgsSeq.hasElements();
        if (!all)
        {
            Sequence<beans::PropertyValue> result;
            if (selectedArguments251(items, requestedArgsSeq, result))
                return result;
        }
        // Only the three computed properties use the selection here.
        // Record their presence before calling into the document.
        bool wantExtent = all, wantFilter = all, wantBorder = all;
        for (std::u16string_view name : requestedArgsSeq)
        {
            if (name == u"WinExtent")
                wantExtent = true;
            else if (name == u"PreusedFilterName")
                wantFilter = true;
            else if (name == u"DocumentBorder")
                wantBorder = true;
        }
        auto seqArgsNew = TransformItems(SID_OPENDOC, items);
        comphelper::SequenceAsHashMap seqArgsOld;
        if (all && m_pData->m_seqArguments.hasElements())
        {
            SfxAllItemSet aSet(m_pData->m_pObjectShell->GetPool());
            TransformParameters(SID_OPENDOC, m_pData->m_seqArguments, aSet);
            seqArgsOld = TransformItems(SID_OPENDOC, aSet);
        }

''')
    for key, flag in (('WinExtent', 'wantExtent'), ('PreusedFilterName', 'wantFilter'),
                      ('DocumentBorder', 'wantBorder')):
        model = one(model, 'if (requestedArgs.empty() || requestedArgs.count(u"'+key+'"))',
                    'if ('+flag+')')
    a = model.index('        if (requestedArgs.empty())', model.index(start))
    b = model.index('        return seqArgsNew.getAsConstPropertyValueList();', a)
    old = model[a:b]
    return one(model, old, '''        if (all)
        {
            // Preserve order, duplicate properties and their metadata in the
            // cache. Usually nothing changes after the first full query.
            const auto& args = m_pData->m_seqArguments;
            sal_Int32 keep = 0;
            for (const auto& arg : args)
                if (!seqArgsOld.contains(arg.Name))
                {
                    seqArgsNew[arg.Name] = arg.Value;
                    ++keep;
                }
            if (keep != args.getLength())
            {
                Sequence<beans::PropertyValue> retained(keep);
                if (keep)
                    std::copy_if(args.begin(), args.end(), retained.getArray(),
                        [&](const auto& arg) { return !seqArgsOld.contains(arg.Name); });
                m_pData->m_seqArguments = std::move(retained);
            }
        }

''')


# Keep the implementation in one framework translation unit. All three
# callers already hold a live model. No document or property survives this call.
signature = """bool modelFlag251(const css::uno::Reference<css::frame::XModel>& model,
                  const OUString& key)"""
reader = signature + """
{
    const css::uno::Reference<css::frame::XModel3> selected(model, css::uno::UNO_QUERY);
    const auto values = selected.is() ? selected->getArgs2({ key }) : model->getArgs();
    // XModel3 permits extra arguments. SequenceAsHashMap assigns in
    // forward order, so the last occurrence wins even for an invalid type.
    for (sal_Int32 i = values.getLength(); i > 0; --i)
    {
        const auto& arg = values[i - 1];
        if (arg.Name == key)
        {
            bool result = false;
            return (arg.Value >>= result) && result;
        }
    }
    return false;
}
"""

callers = {
    'layoutmanager/helpers': ("""        comphelper::SequenceAsHashMap aDesc(xModel->getArgs());
        return aDesc.getUnpackedValueOrDefault(utl::MediaDescriptor::PROP_PREVIEW, false);""",
        '        return modelFlag251(xModel, utl::MediaDescriptor::PROP_PREVIEW);'),
    'helper/statusindicatorfactory': ("""            comphelper::SequenceAsHashMap lDocArgs(xModel->getArgs());
            bHiddenDoc = lDocArgs.getUnpackedValueOrDefault(
                utl::MediaDescriptor::PROP_HIDDEN,
                false);""",
        '            bHiddenDoc = modelFlag251(xModel, utl::MediaDescriptor::PROP_HIDDEN);'),
    'uielement/toolbarmanager': ("""            Sequence< PropertyValue > aSeq = xModel->getArgs();
            comphelper::SequenceAsHashMap aMediaDescriptor(aSeq);
            bPluginMode = aMediaDescriptor.getUnpackedValueOrDefault(utl::MediaDescriptor::PROP_VIEWONLY, false );""",
        '            bPluginMode = modelFlag251(xModel, utl::MediaDescriptor::PROP_VIEWONLY);'),
}


def consumers(src, out):
    for name, (before, after) in callers.items():
        path = Path('framework/source')/(name+'.cxx')
        text = one((src/path).read_text(), before, after)
        defining = name == 'layoutmanager/helpers'
        decl = reader if defining else signature+';'
        head = '#include <com/sun/star/frame/XModel3.hpp>\n' if defining else ''
        marker = '\nnamespace framework'
        text = one(text, marker, '\n'+head+'namespace framework {\n'+decl+'\n}\n'+marker)
        dest = out/path
        if src != out:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                raise ValueError('overlapping framework edit: '+name)
        dest.write_text(text)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    (root/unit).write_text(transform((root/unit).read_text(), (root/media).read_text()))
    consumers(root, root)
