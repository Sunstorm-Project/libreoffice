# SPDX-License-Identifier: MPL-2.0
"""Check the real configuration reader against the installed XML, then inject a bad row."""
from pathlib import Path
from xml.etree import ElementTree as ET
import runpy
import shutil
import sys

before,after,out=map(Path,sys.argv[1:])
api=runpy.run_path(str(Path(__file__).with_name('controller-records251.py')))
api['verify_packed'](after)
def reject(root):
    try:
        api['verify_packed'](root)
    except ValueError:
        return
    raise ValueError('accepted unconverted or damaged controller set')
reject(before)
expected={}
for kind,count in {**api['sizes'],'StatusBar':1}.items():
    leaf=api['prefix']+kind+'.set251'
    raw=(before/leaf).read_bytes()
    packed=(after/leaf).read_bytes()
    if kind=='StatusBar':
        assert packed==raw
    else:
        assert api['pack'](raw,kind)==packed and packed.count(b'sst-controller251=')==count
    for item in ET.fromstring(raw)[0][0]:
        name=api['oor']+'name'
        props={p.get(name):p[0].text or '' for p in item}
        expected[(kind,item.get(name))]=[props.get(k,'') for k in api['fields']]
    if kind=='StatusBar':
        continue
    for bad in (packed,raw.replace(b'<value>',b'<value>|',1),
                raw.replace(b'oor:op="replace"',b'oor:op="modify"',1),
                raw.replace(b'oor:name="Controller"',b'oor:name="Other"',1)):
        try:
            api['pack'](bad,kind)
        except ValueError:
            continue
        raise ValueError(('accepted malformed controller set',kind))
for label in ('before','after'):
    seen={}
    for row in (out/(label+'.rows')).read_text().splitlines():
        kind,name,*values=row.split('\t')
        key=(kind,name)
        assert expected[key]==values,(key,values,expected[key])
        seen[key]=seen.get(key,0)+1
    assert seen==dict.fromkeys(expected,2)
    trace=(out/(label+'.trace')).read_text().splitlines()
    marks=[i for i,line in enumerate(trace) if line.startswith('controllers ')]
    assert len(marks)==13
    for i,kind in enumerate(('PopupMenu','StatusBar','ToolBar')):
        start,first,repeat,edited,expanded=marks[4*i:4*i+5]
        loads=[j for j,line in enumerate(trace) if line.startswith('keys251 ') and api['prefix']+kind+'.set251' in line]
        assert len(loads)==1 and start<loads[0]<first
        assert trace[first].split()[3]==trace[repeat].split()[3]
        if label=='after' and kind!='StatusBar':
            assert not any(line.startswith('record251 ') for line in trace[start:repeat])
            assert sum(line.startswith('record251 ') for line in trace[repeat:edited])==1
            assert sum(line.startswith('record251 ') for line in trace[repeat:expanded])==api['sizes'][kind]
print(len(expected),'controller rows matched twice with one expansion per edited set')
shutil.copytree(after,out/'broken')
path=out/'broken'/(api['prefix']+'PopupMenu.set251')
data=path.read_bytes()
idx=data.rindex(b'|sst251|U')+8
path.write_bytes(data[:idx]+b'W'+data[idx+1:])
reject(out/"broken")
