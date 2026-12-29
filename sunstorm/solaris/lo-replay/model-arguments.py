# SPDX-License-Identifier: MPL-2.0
"""Keep common XModel3 queries proportional to the requested document properties."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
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
    # Ordinary extra properties have one unambiguous typed source.
    # Validate the two slot-dependent strings separately below.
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
    for key, sid in [('FilterName', 'SID_FILTER_NAME'), ('SuggestedSaveAsName', 'SID_DEFAULTFILENAME')]:
        decl = 'aSfxStringItem_Impl), u"'+key+'"_ustr, '+sid+' }'
        if formal.count(decl) != 1:
            raise ValueError('review formal argument '+key)
    markers = ['const SfxFormalArgument &rArg = pSlot->GetFormalArgument( nArg );',
               'const SfxPoolItem* pItem = rSet.GetItem<SfxPoolItem>(nWhich, false);',
               'if (!pItem->QueryValue(aSequ[rArg.aName]))',
               'if ( const SfxStringItem *pItem = rSet.GetItemIfSet( SID_SUGGESTEDSAVEASNAME, false) )',
               'aSequ[sSuggestedSaveAsName] <<= pItem->GetValue();']
    out = out[out.index('    sal_uInt16 nFormalArgs = pSlot->GetFormalArgumentCount();'):]
    if (any(out.count(marker) != 1 for marker in markers)
            or sorted(markers, key=out.index) != markers or 'aSequ[sFilterName]' in out):
        raise ValueError('review media output precedence')
    return '''// These direct fields have the same types and parent lookup rules as
// TransformItems. Absence, false and an empty string are distinct values.
static bool readArgument251(const SfxItemSet& rSet, const SfxSlot& slot,
                            const OUString& name, Any& value)
{
'''+''.join(result)+'''    // The title helper asks for DocumentTitle and SuggestedSaveAsName.
    // AutoRecovery pairs FilterName with NoAutoSave. TransformItems writes
    // additional values last, including an explicitly empty suggestion.
    const bool suggested = name == "SuggestedSaveAsName";
    if (!suggested && name != "FilterName")
        return false;
    if (suggested)
        if (auto item = rSet.GetItemIfSet(SID_SUGGESTEDSAVEASNAME, false))
        {
            value <<= item->GetValue();
            return true;
        }
    // Follow the actual method slot, not the generic input parameter list.
    // Do not manufacture a property for an absent or inherited item.
    for (sal_uInt16 i = 0; i < slot.GetFormalArgumentCount(); ++i)
    {
        const auto& arg = slot.GetFormalArgument(i);
        if (arg.aName != name)
            continue;
        if (arg.nSlotId != (suggested ? SID_DEFAULTFILENAME : sal_uInt16(SID_FILTER_NAME))
            || arg.pType->nAttribs)
            return false;
        const auto which = rSet.GetPool()->GetWhichIDFromSlotID(arg.nSlotId);
        const auto* item = rSet.GetItem<SfxPoolItem>(which, false);
        if (!item)
            return true;
        return rSet.GetItemState(which) == SfxItemState::SET && item->QueryValue(value)
            && value.hasValue();
    }
    return false;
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
    if (!readArgument251(items, *slot, names[0], values[0])
        || (pair && !readArgument251(items, *slot, names[1], values[1])))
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


def attachment(model):
    # The cache must never retain transport handles or secrets, even if
    # the supplied value has the wrong type. Guard the upstream policy.
    start = model.index('        Sequence< sal_Int32 > aWinExtent;', model.index('SfxBaseModel::attachResource('))
    end = model.index('        SfxMedium* pMedium = pObjectShell->GetMedium();',start)
    block = model[start:end]
    if sha256(block.encode()).hexdigest() != '6393fc2cd08e9846d9df9b2d04badd2517434fab8fe859de1acd4ea8a1f2fa72':
        raise ValueError('review attached document arguments')
    blocked = block.split('beans::PropertyValue* pStripped =')[1]
    fields = re.findall(r'rProp.Name == "(\w+)"',blocked)
    first = block.split('        for (const beans::PropertyValue & rProp : rArgs)\n        {\n',1)[1]
    first = first.split('\n        }\n        Sequence<beans::PropertyValue> aStrippedArgs')[0]
    # Reuse each existing action and conversion. Only construct its
    # temporary when its exact key has been selected.
    actions = []
    for name in fields[:4]:
        pos = first.index('rProp.Name == "'+name+'"')
        cond = first.index(' && ', pos)+4
        stop = first.index('\n            }',cond)+len('\n            }')
        action = first[cond:stop]
        decl = {'WinExtent':'Sequence<sal_Int32> aWinExtent;',
                'BreakMacroSignature':'bool bBreakMacroSign = false;',
                'MacroEventRead':'bool bMacroEventRead = false;',
                'RemoteContentFound':'css::uno::Sequence<css::beans::PropertyValue> aRemoteContent;'}[name]
        action = ('            if ( '+action).replace('\n','\n    ')
        actions.append('            if (rProp.Name == "'+name+'")\n            {\n                '+decl+
                       '\n    '+action+'\n                return false;\n            }')
    stripped = ' ||\n                     '.join('rProp.Name == "'+name+'"' for name in fields[4:])
    body = '''        RetainArguments251 retained(rArgs.getLength());
        auto keep = [&](const beans::PropertyValue& rProp) {
'''+'\n'.join(actions)+'''
            return !('''+stripped+''');
        };
        for (const auto& arg : rArgs)
            retained.append(keep(arg));
        m_pData->m_seqArguments = retained.select(rArgs);

'''
    model = one(model,block,body)
    marker = 'sal_Bool SAL_CALL SfxBaseModel::attachResource('
    return one(model,marker,'''namespace {
// One decision per input, no property copies during callbacks. Allocate
// the final UNO sequence at its exact length after all effects succeed.
class RetainArguments251
{
    unsigned char local[32];
    std::unique_ptr<unsigned char[]> extra;
    unsigned char* flags;
    sal_Int32 used = 0;
    sal_Int32 count = 0;
public:
    explicit RetainArguments251(sal_Int32 length)
        : extra(length > 32 ? new unsigned char[length] : nullptr)
        , flags(extra ? extra.get() : local)
    {}
    void append(bool keep)
    {
        flags[used++] = keep;
        count += keep;
    }
    bool changed() const { return used != count; }
    Sequence<beans::PropertyValue> select(const Sequence<beans::PropertyValue>& input) const
    {
        if (!changed()) return input;
        if (!count) return {};
        Sequence<beans::PropertyValue> result(count);
        auto out = result.getArray();
        for (sal_Int32 i = 0; i < used; ++i)
            if (flags[i]) *out++ = input[i];
        return result;
    }
};
}

'''+marker)


def media_probe(source):
    # Recognize a superset of all incoming property names, including
    # qualified members. A collision must only cause extra conversion.
    conversion = source[source.index('static bool isMediaDescriptor('):
                        source.index('comphelper::SequenceAsHashMap TransformItems(')]
    if sha256(conversion.encode()).hexdigest() != '8d4bc1a43602d678971748eb391a6c903d386794211338abb5b641ebba964bf0':
        raise ValueError('review open-document conversion before omitting empty sets')
    fields = runpy.run_path(str(Path(__file__).with_name('media-arguments.py')))['input_fields']
    formal, special, *_ = fields(source)
    masks = [0] * 26
    for name in formal + special:
        if not re.fullmatch('[A-Z][a-zA-Z0-9]{2,}', name):
            raise ValueError('review media prefix '+name)
        masks[ord(name[0])-65] |= 1 << ((ord(name[1]) + ord(name[2])) & 31)
    return '''// Three leading characters also cover compound field names. Only
// negative matches are decisive. Never retain a result across callbacks.
static bool needsMediaItems251(const Sequence<beans::PropertyValue>& args)
{
#ifndef DBG_UTIL
    static constexpr unsigned prefixes[] = {
        ''' + ', '.join(hex(bits)+'u' for bits in masks) + '''
    };
    for (const auto& arg : args)
    {
        std::u16string_view name = arg.Name;
        if (name.size() >= 3 && name[0] >= u'A' && name[0] <= u'Z'
            && (prefixes[name[0]-u'A'] & (1u << ((name[1]+name[2]) & 31))))
            return true;
    }
    const auto* slot = SFX_SLOTPOOL().GetSlot(SID_OPENDOC);
    if (slot && slot->IsMode(SfxSlotMode::METHOD))
        return false;
#else
    (void)args;
#endif
    return true;
}

'''


def transform(model, source):
    model = attachment(model)
    marker = 'sal_Bool SAL_CALL SfxBaseModel::attachResource('
    model = one(model, marker, media_probe(source)+marker)
    medium = '        if ( pMedium )\n        {\n            SfxAllItemSet aSet( pObjectShell->GetPool() );'
    # GetItemSet may initialize the medium even when there is nothing to put.
    model = one(model, medium, medium.replace('        if ( pMedium )', '''        if (pMedium && !needsMediaItems251(rArgs))
            (void)pMedium->GetItemSet();
        else if (pMedium)'''))
    model = one(model, '#include <svl/itemset.hxx>',
                '#include <svl/itemset.hxx>\n#include <svl/intitem.hxx>\n#include <svl/itempool.hxx>\n#include <sfx2/msg.hxx>')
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
        if (all && m_pData->m_seqArguments.hasElements() && needsMediaItems251(m_pData->m_seqArguments))
        {
            SfxAllItemSet aSet(m_pData->m_pObjectShell->GetPool());
            TransformParameters(SID_OPENDOC, m_pData->m_seqArguments, aSet);
            // Opaque properties can survive every full descriptor query.
            // An empty, parentless set has no values to convert back.
            if (aSet.Count() || aSet.GetParent())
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
            if (seqArgsOld.empty())
            {
                for (const auto& arg : args)
                    seqArgsNew[arg.Name] = arg.Value;
            }
            else
            {
                RetainArguments251 retained(args.getLength());
                for (const auto& arg : args)
                {
                    const bool keep = !seqArgsOld.contains(arg.Name);
                    retained.append(keep);
                    if (keep)
                        seqArgsNew[arg.Name] = arg.Value;
                }
                if (retained.changed())
                    m_pData->m_seqArguments = retained.select(args);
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


# getArgs2 may return unrelated properties. Read only the last occurrence
# of each requested key, matching SequenceAsHashMap including type errors.
pair_reader = """    const auto read251 = [&args251](const OUString& key, auto missing) {
        for (sal_Int32 i = args251.getLength(); i > 0; --i)
        {
            const auto& arg = args251[i-1];
            if (arg.Name == key)
            {
                decltype(missing) result{};
                if (arg.Value >>= result)
                    return result;
                break;
            }
        }
        return missing;
    };"""


def pair_consumers(src, out, *, layered=False):
    for name, local, receiver, fields in (
            ('fwe/helper/titlehelper', 'aDescriptor', 'xModel', ('DOCUMENTTITLE', 'SUGGESTEDSAVEASNAME')),
            ('services/autorecovery', 'lDescriptor', 'xDocument', ('FILTERNAME', 'NOAUTOSAVE'))):
        path = Path('framework/source')/(name+'.cxx')
        dest = out/path
        # factory-fields251 also edits the title helper in the SS2 overlay.
        edited = layered and local == 'aDescriptor'
        source = dest if edited else src/path
        if dest.exists() and src != out and not edited:
            raise ValueError('overlapping framework edit: '+name)
        text = source.read_text()
        marker = '    comphelper::SequenceAsHashMap '+local+'('
        start = text.index(marker+('\n        ' if local == 'aDescriptor' else '')+receiver+'->getArgs2(')
        end = text.index('\n}', start)
        body = text[start:end]
        args, rest = body.split(';', 1)
        if (not args.endswith('))') or len(re.findall(r'\b'+local+r'\b', body)) != 3
                or rest.count(local+'.getUnpackedValueOrDefault(') != 2
                or any(args.count('PROP_'+key) != 1 or rest.count('PROP_'+key) != 1 for key in fields)):
            raise ValueError('review selected properties: '+name)
        changed = ('    const auto args251 = '+args[len(marker):-1].strip()+';\n'+pair_reader
                   + rest.replace(local+'.getUnpackedValueOrDefault(', 'read251('))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(one(text, body, changed))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    (root/unit).write_text(transform((root/unit).read_text(), (root/media).read_text()))
    consumers(root, root)
    pair_consumers(root, root)
