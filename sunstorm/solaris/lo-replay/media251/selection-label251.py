# SPDX-License-Identifier: MPL-2.0
"""Use the selection menu's translation keys for the status hint without building a menu."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

unit = Path('svx/source/stbctrls/selctrl.cxx')
resource = Path('svx/uiconfig/ui/selectionmenu.ui')


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review selection control: '+old[:65])
    return source.replace(old, new)


def check_builder(src):
    # insertObject takes ownership of temporary maps. Check every handoff
    # before building from a refreshed upstream or an older source archive.
    builder = ' '.join((src/'include/vcl/widgetbuilder.hxx').read_text().split())
    calls = ('pCurrentChild = insertObject(pParent, sClass, sType, sID, aProperties, '
             'aPangoAttributes, aAtkAttributes); ')
    active = ('} if (!aItems.empty()) { const sal_Int32 nActiveIndex = '
              'BuilderBase::extractActive(aProperties); '
              'insertComboBoxOrListBoxItems(pCurrentChild, aItems, nActiveIndex); } '
              'return pCurrentChild; }')
    if (builder.count(calls) != 2 or calls+active not in builder
            or calls+'aProperties.clear(); aPangoAttributes.clear(); aAtkAttributes.clear();' not in builder
            or 'insertMenuObject(pParent, pSubMenu, sClass, sID, aProperties, aAtkProperties, aAccelerators); }'
            not in builder):
        raise ValueError('review widget property lifetimes')
    impl = (src/'vcl/source/window/builder.cxx').read_text()
    read = impl.split('sal_Int32 BuilderBase::extractActive(')[-1].split('\n}')[0]
    if read.count('rMap.') != 3 or 'rMap.find(u"active"_ustr)' not in read:
        raise ValueError('review active row lookup')


def labels(source, xml):
    root = ET.fromstring(xml)
    if root.get('domain') != 'svx':
        raise ValueError('review selection domain')
    menu, = root.findall('object')
    if (menu.get('class'), menu.get('id')) != ('GtkMenu', 'menu'):
        raise ValueError('review selection menu')
    mapping = {}
    for item in menu.findall('child/object'):
        label, = item.findall("property[@name='label']")
        ident = item.get('id')
        if (not ident or ident in mapping or item.get('class') != 'GtkRadioMenuItem'
                or label.get('translatable') != 'yes' or not label.get('context')
                or len(label) or not label.text):
            raise ValueError('review selection label')
        mapping[ident] = (label.get('context'), label.text)
    switch = source.split('OUString SelectionTypePopup::state_to_id(sal_uInt16 nState)\n{')[-1].split('\n}')[0]
    cases = re.findall(r'case (\d+): return u"(\w+)"_ustr;', switch)
    if ('default: // fall through\n        case 0:' not in switch or len(cases) != 4
            or switch.count('case ') != len(cases) or [n for n,_ in cases] != list('0123')
            or len(mapping) != 4 or {key for _,key in cases} != mapping.keys()):
        raise ValueError('review selection modes')
    return [mapping[key] for _,key in cases]


def render(source, xml):
    # The merged Solaris desktop already links VCL's mnemonic conversion.
    # Keep the translation domain, runtime hooks and order of BuilderBase::finalizeValue.
    rows = ['        { '+json.dumps(ctx, ensure_ascii=False)+', u8'+json.dumps(text, ensure_ascii=False)+' },'
            for ctx,text in labels(source, xml)]
    source = once(source, '#include <vcl/event.hxx>', '#include <vcl/builder.hxx>\n#include <vcl/event.hxx>')
    source = once(source, '    OUString GetItemTextForState(sal_uInt16 nState) { return m_xMenu->get_label(state_to_id(nState)); }\n', '')
    anchor = '/// Popup menu to select the selection type'
    source = once(source, anchor, '''// Generated from the same radio labels as the popup. Translate on each
// state update so locale and string hook changes remain visible.
OUString selectionLabel251(sal_uInt16 nState)
{
    static constexpr TranslateId labels[] = {
'''+'\n'.join(rows)+'''
    };
    OUString label = SvxResId(labels[nState < 4 ? nState : 0]);
    if (ResHookProc hook = Translate::GetReadStringHook())
        label = (*hook)(label);
    return BuilderUtils::convertMnemonicMarkup(label);
}

'''+anchor)
    source = once(source, '        SelectionTypePopup aPop(GetStatusBar().GetFrameWeld(), mnState);\n', '')
    return once(source, 'aPop.GetItemTextForState(mnState)', 'selectionLabel251(mnState)')


def apply(src, out):
    text = render((src/unit).read_text(), (src/resource).read_bytes())
    target = out/unit
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x') as stream:
        stream.write(text)
