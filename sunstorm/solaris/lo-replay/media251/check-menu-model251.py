# SPDX-License-Identifier: MPL-2.0
"""Generate SAX fixtures and independent expected preorder IDs from the installed menus."""
from pathlib import Path
import sys
import runpy
from xml.etree import ElementTree as ET
import json

NS = '{http://openoffice.org/2001/menu}'
STYLE = {'text': 'ItemStyle::TEXT', 'radio': 'ItemStyle::RADIO_CHECK', 'image': 'ItemStyle::ICON'}


def emit(path, module):
    # A synthetic policy deliberately skips adjacent commands and a whole subtree.
    # Zero marks everything omitted, including children of a hidden parent.
    rows = []
    filtered = 0

    def visit(item, visible):
        nonlocal filtered
        assert item.tag in {NS + k for k in ('menu', 'menuitem', 'menuseparator')}
        assert item.attrib.keys() <= {NS + 'id', NS + 'style'}
        command = item.get(NS + 'id', '')
        style = item.get(NS + 'style', '')
        assert bool(command) == (item.tag != NS + 'menuseparator')
        bits = ' | '.join(STYLE[token] for token in style.split('+') if token) or '0'
        menu = item.tag == NS + 'menu'
        popup = len(item) != 0
        assert not popup or (menu and len(item) == 1 and item[0].tag == NS + 'menupopup')
        visible = visible and not (command.startswith('.uno:Open') or
                                   command in ('.uno:TemplateMenu', '.uno:SafeMode'))
        filtered += int(visible)
        index = len(rows)
        row = (json.dumps(command), json.dumps(style), bits, int(menu), int(popup),
               filtered if visible else 0)
        rows.append(None)
        if popup:
            for child in item[0]:
                visit(child, visible)
        rows[index] = (*row, len(rows), filtered + 1)

    root = ET.parse(path / module / 'menubar/menubar.xml').getroot()
    assert root.tag == NS + 'menubar' and len(root) > 0
    for child in root:
        assert child.tag == NS + 'menu'
        visit(child, True)
    print('static const Node', module + '[] = {')
    for row in rows:
        print('    {' + ', '.join(map(str, row)) + '},')
    print('};')


# Include the production builder as compiled in this candidate.
here = Path(__file__).parent
header = (here / 'menu-plan251.hxx').read_text()
body = (here / 'menu-plan251.inc').read_text()
decl = header[header.index('struct MenuPlan251'):header.index('    static void configure(')]
manager = Path(sys.argv[2]).read_text()
start = manager.index('void MenuPlan251::fill(')
fill = manager[start:manager.index('\n}',start)+2]
assert 'plan->reserve(' in fill and 'menuRead251(' in fill
Path('plan251.inc').write_text(decl + '\n};\n' + body + '\n' + fill)
for name in ('swriter', 'scalc', 'sdraw'):
    emit(Path(sys.argv[1]), name)

# Exercise the actual branch dispatch with real UNO references and a counted provider.
source = Path('/src/vcl/source/helper/commandinfoprovider.cxx')
provider = runpy.run_path(str(here/'command-index251.py'))['provider'](source.read_text())
body = provider[provider.index('static bool experimental251('):provider.index('OUString GetModuleIdentifier(')]
bridge = provider[provider.rindex('bool menuExperimental251('):provider.rindex('}')]
Path('policy251.inc').write_text(body + '\n}\n' + bridge)
