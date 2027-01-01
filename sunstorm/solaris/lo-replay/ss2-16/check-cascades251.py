# SPDX-License-Identifier: MPL-2.0
"""Exercise installed submenu bindings with synthetic private traces."""
import json
from pathlib import Path
import runpy
import sys

here=Path(__file__).resolve().parent
test=runpy.run_path(str(here/'exercise-cascades251.py'))
session=runpy.run_path(str(here/'exercise-session251.py'))
token=test['probe']['token']
entries=list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))


def block(owner,rows):
    lines=[f'control251 menu 1 {owner:x} 0 {len(rows)}']
    for i,(child,command,enabled) in enumerate(rows):
        lines.append(f'control251 row {owner:x} {i} {i+1} {child:x} {enabled} 0 {token(command)}')
    lines.append(f'control251 end {owner:x}')
    return ('\n'.join(lines)+'\n').encode()


for app in ('writer','calc','draw'):
    plan=[name for name,_,_ in session['plan'](app)]
    assert plan.count('cascades')==1 and plan.index('headings')<plan.index('cascades')<plan.index('front-panel')
    items=[e for e in entries if e['app']==app and e['area']=='menubar']
    commands=[e['command'] for e in items if not e['parents'] and e['kind']=='cascade'
              and e['control'].rsplit('#',1)[0]==f'modules/s{app}/menubar/menubar.xml']
    assert commands==test['top']['commands'](app)
    trace=block(1,[(i,c,1) for i,c in enumerate(commands,2)])
    expected={}
    first=None
    for i,c in enumerate(commands,2):
        rows=[r for r in items if r['parents']==[c] and r['kind']=='cascade']
        expected[c]=[(token(r['command']),'offered',[r['control']]) for r in rows]
        trace+=block(i,[(i*100+k,r['command'],1) for k,r in enumerate(rows)]+
                     [(i*100+97,'fixture:disabled',0),(0,'fixture:leaf',1)])
        for k,r in enumerate(rows):
            children=[e for e in items if e['parents']==[c,r['command']]]
            if first is None:
                first=(i,c,r)
            trace+=block(i*100+k,[(0,children[0]['command'] if children else 'fixture:dynamic',1)])
    mapping,opened=test['bindings'](entries,app,trace)
    assert mapping==expected
    assert opened=={(token(c),t) for c,rows in expected.items() for t,_,_ in rows}
    i,c,r=first
    ambiguous,_=test['bindings'](entries+[dict(r,control='fixture#2')],app,trace)
    assert ambiguous[c][0][1]=='ambiguous'
    changed,_=test['bindings']([dict(e,kind='item') if e==r else e for e in entries],app,trace)
    assert changed[c][0][1]=='kind-changed'
    for bad in (trace+block(i,[(0,'fixture:leaf',1)]),trace.rsplit(b'control251 end',1)[0]):
        try:
            test['bindings'](entries,app,bad)
        except ValueError:
            pass
        else:
            raise AssertionError('accepted incomplete or inconsistent submenu trace')
    print(app,len(opened),'installed submenu paths reconciled against synthetic populations')
