# SPDX-License-Identifier: MPL-2.0
"""Audit unopened panes separately from the two Edit-menu accelerator cycles."""
import argparse
from pathlib import Path
import re
from xml.etree import ElementTree as ET

apps = {'writer': ('swriter','warm-writer'), 'calc': ('scalc','results'), 'draw': ('sdraw','warm-draw')}
ns = '{http://openoffice.org/2001/menu}'
event = re.compile(rb'menurows251 (reserve|open) first=(\d+) next=(\d+)')


def menu_path(tree, app):
    return (tree/'libreoffice/share/config/soffice.cfg/modules'/apps[app][0]/'menubar/menubar.xml')


def inventory(tree, app):
    xml = menu_path(tree, app)
    counts = {}
    for item in ET.parse(xml).getroot():
        cmd = item.attrib[ns+'id']
        if item.tag != ns+'menu' or cmd in counts:
            raise ValueError(('unexpected top level',cmd))
        counts[cmd] = sum(n.tag != ns+'menupopup' for n in item.iter()) - 1
    if list(counts)[-2:] != ['.uno:WindowList','.uno:HelpMenu'] or list(counts)[1] != '.uno:EditMenu':
        raise ValueError('review dynamic or Edit menu positions')
    return list(counts.items())[:-2]


def audit(entries, raw, edit=False, *, stock_bytes=None):
    if stock_bytes is not None:
        events = [row for row in raw.splitlines() if row.startswith(b'stockMenu251')]
        if events != [b'stockMenu251 %d' % stock_bytes]:
            raise ValueError(('expected one generated menubar', stock_bytes, events))
    planned = {}
    opened = []
    first = 2  # top-level id=1, followed by its first child
    for line in raw.splitlines():
        if not line.startswith(b'menurows251'):
            continue
        m = event.fullmatch(line)
        if not m:
            raise ValueError(('malformed menu event',line))
        key = lo,hi = int(m[2]),int(m[3])
        if m[1] == b'reserve':
            if len(planned) == len(entries) or opened:
                raise ValueError('extra plan or reserve after activation')
            command, limit = entries[len(planned)]
            # The installed policy can omit experimental rows.
            if first != lo or not 0 < hi-lo <= limit or hi > 65535:
                raise ValueError(('unexpected menu range',command,key,first,limit))
            planned[key] = command
            first = hi+1
        else:
            if len(planned) != len(entries) or key not in planned:
                raise ValueError(('unmatched activation',key))
            opened.append(planned[key])
    if len(planned) != len(entries) or opened != (['.uno:EditMenu'] if edit else []):
        raise ValueError(('menu use',len(planned),len(entries),opened))
    return len(planned), sum(b-a for a,b in planned), opened


def run(tree, vm, edit):
    # Earlier packages lacked the selector even when the generator was linked.
    # Only the marked suite driver uses this selector. Accelerator captures
    # can use another launcher.
    marked = not edit and 'stockMenu251' in (tree/'exercise251.sh').read_text()
    for app,(_,folder) in apps.items():
        entries = inventory(tree,app)
        length = menu_path(tree,app).stat().st_size if marked else None
        if edit:
            capture, = vm.glob(app+'-menu.*/serial')
            paths = [capture]
        else:
            paths = [vm/folder/(app+'-'+mode+'.log') for mode in ('open','reopen')]
        for path in paths:
            print(app, path.name, *audit(entries,path.read_bytes(),edit,stock_bytes=length))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('tree',type=Path)
    parser.add_argument('vm',type=Path)
    parser.add_argument('--edit',action='store_true')
    args = parser.parse_args()
    run(args.tree,args.vm,args.edit)
