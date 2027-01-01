# SPDX-License-Identifier: MPL-2.0
"""Check menu trace reconciliation independently of activation results."""
from pathlib import Path
import runpy

tool=runpy.run_path(str(Path(__file__).with_name('menu-observations251.py')))
token=tool['token']
edit=token('.uno:EditMenu')
undo=token('.uno:Undo')
unknown=token('private:fixture')
sample=f"""control251 menu 0x1 0x1 0 2
control251 row 0x1 1 7 0x2 1 0 {edit}
control251 end 0x1
control251 menu 1 2 0 2
control251 row 2 0 41 0 0 0 {undo}
control251 row 2 1 42 (nil) 1 1 {unknown}
control251 end 2
control251 menu 4 4 1 1
control251 row 4 0 1 0 1 0 {undo}
control251 end 4
control251 menu 1 3 0 1
control251 row 3 0 1 0 1 0 {undo}
control251 end 3"""
def item(control,area,command,parents,kind='item'):
    return dict(app='writer',control=control,area=area,command=command,parents=parents,kind=kind)

inventory=[item('file#1','menubar','.uno:EditMenu',[],'cascade'),
           item('file#2','menubar','.uno:Undo',['.uno:EditMenu']),
           item('context#1','popupmenu','.uno:Undo',[]),
           item('context2#1','popupmenu','.uno:Undo',[])]
rows=list(tool['reconcile'](inventory,'writer',sample.splitlines()))
assert [r['state'] for r in rows]==['offered','offered','unlisted','ambiguous','unresolved-parent']
assert rows[1]['candidates']==['file#2'] and not rows[1]['enabled'] and rows[2]['checked']
assert all('outcome' not in r for r in rows)
dynamic=sample.replace('2 0 41 0 0 0','2 0 41 0x6 0 0')
changed=list(tool['reconcile'](inventory,'writer',dynamic.splitlines()))
assert changed[1]['state']=='kind-changed' and changed[1]['kind']=='cascade'
assert changed[1]['candidates']==['file#2'] and not changed[1]['enabled']
assert not any('outcome' in r for r in changed)
for broken in [sample[:-1],sample.replace('2 0 41','2 2 41'),sample.replace('end 2','end 1')]:
    try:
        list(tool['reconcile'](inventory,'writer',broken.splitlines()))
    except ValueError:
        continue
    raise AssertionError('incomplete or corrupted trace was accepted')
print('Nested, disabled, unlisted, ambiguous, orphaned and incomplete menu captures checked')

framed=('catalog-start-aabbccdd\n'+sample+'\ncatalog-end-aabbccdd\n').encode()
trace=tool['trace_block'](framed,'aabbccdd')
inventory.append(item('file#3','menubar','.uno:Copy',['.uno:EditMenu']))
summary=tool['survey'](inventory,'writer',trace,['.uno:EditMenu','.uno:PickList'])
assert summary['missing']==['.uno:PickList']
assert [i['states'] for i in summary['direct']]==[['enabled'],['disabled'],['not-observed']]
assert [r['state'] for r in summary['unresolved']]==['unlisted','unresolved-parent']
assert 'outcome' not in repr(summary)
for invalid in (framed*2,framed[:-12],framed.replace(b'control251 row',b'other row'),
                framed.replace(b'catalog-end-aabbccdd',b'catalog-end-abcdabcd')):
    try:
        tool['trace_block'](invalid,'aabbccdd')
    except ValueError:
        continue
    raise AssertionError('invalid survey frame')
print('Private menu trace framing and separate enabled, disabled and unseen inventory checks passed')
