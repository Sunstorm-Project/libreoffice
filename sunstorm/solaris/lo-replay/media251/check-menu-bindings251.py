# SPDX-License-Identifier: MPL-2.0
"""Compare the native menu traversals using upstream VCL accessors and an Xt sink."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])/'vcl/source/window'
menu = (src/'menu.cxx').read_text()
items = (src/'menuitemlist.cxx').read_text()
header = (src/'menuitemlist.hxx').read_text()
prior = subprocess.check_output(['git','show','006d7cd11520cf81503cc1f9bcfaf81035ddfcf7:./native-panel.cxx'],cwd=here,text=True)
trial = (here/'native-panel.cxx').read_text()


def block(text,start,end='\n}'):
    i = text.index(start)
    return text[i:text.index(end,i)+len(end)]


def fixture(code,ns):
    types = code[code.index('namespace {')+11:code.index('struct Panel')]
    methods = block(code,'void populate(', '\n}\n}')
    activate = code[code.index('extern "C" void native_free'):code.index('extern "C" void native_release_tools')]
    cascade = block(code,'extern "C" void native_fill')
    return ('namespace '+ns+' {\n'+types+methods[:-1]+activate+cascade+'\n}').replace('extern "C" ','')


code = (here/'check-menu-bindings251.cxx').read_text()
accessors = [block(menu,s) for s in ('sal_uInt16 Menu::GetItemCount(', 'sal_uInt16 Menu::GetItemId(sal_uInt16',
             'MenuItemBits Menu::GetItemBits(', 'PopupMenu* Menu::GetPopupMenu(',
             'KeyCode Menu::GetAccelKey(', 'bool Menu::IsItemChecked(', 'bool Menu::IsItemEnabled(',
             'OUString Menu::GetItemText(', 'OUString Menu::GetItemCommand(')]
lookup = block(items,'MenuItemData* MenuItemList::GetData(')
assert lookup.count('if ( maItemList[ i ]->nId')==1
lookup = lookup.replace('if ( maItemList[ i ]->nId','++comparisons; if ( maItemList[ i ]->nId')
methods = block(header,'    MenuItemData*   GetData(', '\n\n    MenuItemData*   SearchItem').rsplit('\n',1)[0]
code = code.replace('// LIST',methods).replace('// MODEL',lookup+'\n'+'\n'.join(accessors))
code = code.replace('// PANELS', fixture(prior,'Old')+'\n'+fixture(trial,'New'))
cases = []
if len(sys.argv) == 3:
    import json
    from collections import defaultdict
    groups = defaultdict(list)
    for line in Path(sys.argv[2]).read_text().splitlines():
        row = json.loads(line)
        if row['area'] not in ('menubar','popupmenu'):
            continue
        key = (row['area'],row['control'].rsplit('#',1)[0],tuple(row['parents']))
        groups[key].append((int(row['kind']=='cascade'),row['command']))
    if {k[0] for k in groups} != {'menubar','popupmenu'}:
        raise ValueError('missing menu inventory')
    for (area,_,_),entries in groups.items():
        cases.append(f"{int(area=='popupmenu')} {len(entries)}")
        for cascade,cmd in entries:
            cases.append(f"{cascade} {json.dumps(cmd,ensure_ascii=True)}")
elif len(sys.argv)!=2:
    raise ValueError(sys.argv)
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'menus'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=code,text=True,check=True)
    result=subprocess.run([exe],input='\n'.join(cases),text=True,stderr=subprocess.PIPE,
                          env={**os.environ,'SST251_CONTROL_TRACE':'1'})
    if result.returncode:
        sys.stderr.write(result.stderr[-4096:])
        result.check_returncode()
    if cases:
        trace=runpy.run_path(str(here.parent/'ss2-16/menu-observations251.py'))
        panes=trace['panes'](result.stderr.splitlines())
        actual=[(context,[(int(bool(row['child'])),row['token']) for row in rows])
                for root,owner,context,rows in panes if rows]
        expected=[(int(area=='popupmenu'),[(cascade,trace['token'](cmd)) for cascade,cmd in entries])
                  for (area,_,_),entries in groups.items()]
        if actual[:len(expected)]!=expected:
            raise ValueError('control trace did not preserve the offered rows')
        print(len(expected),'menu groups matched command tokens and cascade state')
