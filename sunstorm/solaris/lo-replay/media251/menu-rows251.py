# SPDX-License-Identifier: MPL-2.0
"""Keep parsed XML menu children compact until a descriptor is requested."""
from pathlib import Path
import sys
import textwrap


def once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(('review menu input', before))
    return source.replace(before, after)


def transform_header(s):
    # The accessor borrows the same lock used by the existing factory.
    ctor = '        RootItemContainer();'
    return once(s, ctor, ctor + '''
        const ShareableMutex& menuMutex251() const { return m_aShareMutex; }''')


def transform(s):
    anchor = '#include <xml/menudocumenthandler.hxx>'
    s = once(s, anchor, anchor + '''
#include <uielement/rootitemcontainer.hxx>
#include <com/sun/star/lang/IndexOutOfBoundsException.hpp>
#include <com/sun/star/lang/IllegalArgumentException.hpp>
#include <algorithm>
#include <string>
#include <string_view>
#include <memory>
#include <utility>''')
    method = 'void ReadMenuDocumentHandlerBase::initPropertyCommon('
    begin = s.index(method)
    start = s.index('\n{', begin)
    end = s.index('\n}', start) + 2
    body = s[start:end]
    for index, (name, key) in enumerate((
        ('CommandURL', 'COMMANDURL'), ('HelpURL', 'HELPURL'), ('Container', 'CONTAINER'),
        ('Label', 'LABEL'), ('Style', 'STYLE'), ('Type', 'TYPE')
    )):
        attr = 'm_a' + name
        constant = 'ITEM_DESCRIPTOR_' + key
        if s.count(attr + '( ' + constant + ' )') != 1:
            raise ValueError(('review descriptor fields', attr))
        before = f'pProps[{index}].Name = {attr};'
        body = once(body, before, before.replace(attr, constant))
    if 'pProps[2].Value <<= Reference< XIndexContainer >();' not in body:
        raise ValueError('review XML child interface')
    # Both implementations use the same property types, order and defaults.
    helper = s[begin:start].replace(method, 'static void menuProperties251(') + body
    inc = Path(__file__).with_name('menu-rows251.inc').read_text()
    s = (s[:begin] + helper + '\n\n' + inc + '\n' + s[begin:start] + '''
{
    menuProperties251(rProps, rCommandURL, rHelpId, rLabel, nItemStyleBits);
}''' + s[end:])

    for ctx in ('xComponentContext', 'm_xComponentContext'):
        factory = ('        if ( m_xContainerFactory.is() )\n'
                   '            xSubItemContainer.set( m_xContainerFactory->createInstanceWithContext( '
                   + ctx + ' ), UNO_QUERY );')
        # Only a real XML menubar root starts the compact representation.
        # Standalone popups and external factories keep their own child type.
        parent = ('RootItemContainer', 'm_xMenuBarContainer') if ctx == 'xComponentContext' else (
            'MenuRows251', 'm_xMenuContainer')
        s = once(s, factory, f'''        if (auto* owner = dynamic_cast<{parent[0]}*>({parent[1]}.get()))
            xSubItemContainer.set(new MenuRows251(owner->menuMutex251()));
        else ''' + factory.lstrip())

    for name, child in (('aSubMenuProp', 'xSubItemContainer'),
                        ('aMenuItem', 'Reference< XIndexContainer >()')):
        block = f'''            Sequence< PropertyValue > {name}( 6 );
            initPropertyCommon( {name}, aCommandId, aHelpId, aLabel, nItemBits );
            {name}.getArray()[2].Value <<= {child};

            m_xMenuContainer->insertByIndex( m_xMenuContainer->getCount(), Any( {name} ) );'''
        s = once(s, block, f'''            if (auto* rows = dynamic_cast<MenuRows251*>(m_xMenuContainer.get()))
                rows->append(aCommandId, aHelpId, {child}, aLabel, nItemBits, false);
            else
            {{
''' + textwrap.indent(block, '    ') + '''
            }''')
    block = '''        Sequence< PropertyValue > aMenuSeparator{ comphelper::makePropertyValue(
            ITEM_DESCRIPTOR_TYPE, css::ui::ItemType::SEPARATOR_LINE) };

        m_xMenuContainer->insertByIndex( m_xMenuContainer->getCount(), Any( aMenuSeparator ) );'''
    return once(s, block, '''        if (auto* rows = dynamic_cast<MenuRows251*>(m_xMenuContainer.get()))
            rows->append({}, {}, {}, {}, 0, true);
        else
        {
''' + textwrap.indent(block, '    ') + '''
        }''')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 5):
        raise SystemExit('input.cxx output.cxx [rootitemcontainer.hxx out/uielement/rootitemcontainer.hxx]')
    source, target, *header = map(Path, sys.argv[1:])
    out = transform(source.read_text())
    if header:
        content = transform_header(header[0].read_text())
        header[1].parent.mkdir(parents=True, exist_ok=True)
        header[1].write_text(content)
    target.write_text(out)
