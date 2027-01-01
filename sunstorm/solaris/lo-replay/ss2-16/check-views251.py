# SPDX-License-Identifier: MPL-2.0
"""Synthetic View state tests, plus optional offline replay on original desktops."""
import copy
import json
import tempfile
from types import SimpleNamespace
from pathlib import Path
import runpy
import sys
from PIL import Image

here=Path(__file__).resolve().parent
test=runpy.run_path(str(here/'exercise-views251.py'))
session=runpy.run_path(str(here/'exercise-session251.py'))
entries=list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
token=test['menus']['token']


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(('accepted invalid View evidence',fn.__name__))


def trace(plan,states):
    lines=['control251 menu 1 1 0 1',
           'control251 row 1 0 1 2 1 0 '+token(test['parent']),'control251 end 1']
    for hidden in states:
        lines.append(f'control251 menu 1 2 0 {len(plan)}')
        for i,cmd in enumerate(plan):
            lines.append(f'control251 row 2 {i} {i+1} 0 1 {int(hidden!=cmd)} '+token('.uno:'+cmd))
        lines.append('control251 end 2')
    return ('\n'.join(lines)+'\n').encode()


for app,plan in test['plans'].items():
    cases=[name for name,_,_ in session['plan'](app)]
    assert cases.count('views')==1 and cases.index('cascades')<cases.index('views')<cases.index('front-panel')
    seq=[None]
    for cmd in plan:
        seq.extend((cmd,None,None))
    data=trace(plan,seq)
    controls=test['transitions'](entries,app,data)
    assert list(controls)==list(plan)
    reject(test['transitions'],entries,app,trace(plan,seq[:-2]))
    reject(test['transitions'],entries,app,trace(plan,seq[2:]))
    reject(test['transitions'],entries,app,data.replace(b'row 2 0 1 0 1 ',b'row 2 0 1 0 0 ',1))
    reject(test['transitions'],entries+[controls[plan[0]]],app,data)
    if len(plan)>1:
        reject(test['transitions'],entries,app,trace(plan,[None,plan[-1]]+seq))
    print(app,len(plan),'View controls checked against synthetic native states')
    if len(sys.argv)==2:
        continue
    folder=Path(sys.argv[2])/app/'headings'
    with Image.open(folder/'headings.png') as before, Image.open(folder/'post-ViewMenu-posted.png') as menu:
        span=test['top']['headings'](app,before)[2]
        for cmd in plan:
            test['verify_surface'](app,cmd,before,True)
            reject(test['verify_surface'],app,cmd,before,False)
            if cmd==test['status']:
                broken=before.copy()
                broken.paste(test['base'],test['areas'](app,cmd)[0])
                reject(test['verify_surface'],app,cmd,broken,False)
                broken.paste(test['base'],test['areas'](app,cmd)[1])
                test['verify_surface'](app,cmd,broken,False)
            point=test['locate'](menu,span,cmd,True)
            reject(test['locate'],menu,span,cmd,False)
            reject(test['verify_armed'],menu,point,cmd)
            x,y=point
            broken=menu.copy()
            broken.paste(test['base'],(x-184,y-5,x-175,y+5))
            reject(test['locate'],broken,span,cmd,True)
            assert test['locate'](broken,span,cmd,False)==point
            broken.paste(test['active'],(x-16,y-3,x-13,y+4))
            test['verify_armed'](broken,point,cmd)
            broken.paste(test['base'],(x-172,y-9,x-21,y+9))
            reject(test['verify_armed'],broken,point,cmd)
            reject(test['locate'],broken,span,cmd,False)
        print(app,'reviewed View labels, checked indicators and starting surfaces')

nav=test['navigation']
for app in ('calc','draw'):
    buttons=nav['entries'](entries,app)
    frame=Image.new('RGB',(1152,900),nav['base'])
    for i,entry in enumerate(buttons):
        x=(11 if app=='calc' else 182)+i*20
        frame.paste(nav['light'],(x,852,x+1,870))
        frame.paste(nav['shadow'],(x+19,852,x+20,870))
        color=nav['ink'] if entry['detail']=='add' else nav['shadow']
        for px,py in nav['coords'](nav['patterns'][i]):
            frame.putpixel((x+6+px,856+py),color)
    nav['marks'](frame,app)
    for i,entry in enumerate(buttons):
        x=(11 if app=='calc' else 182)+i*20
        broken=frame.copy()
        broken.paste(nav['base'],(x+1,852,x+19,870))
        reject(nav['marks'],broken,app)
        other=nav['shadow'] if entry['detail']=='add' else nav['ink']
        for px,py in nav['coords'](nav['patterns'][i]):
            broken.putpixel((x+6+px,856+py),other)
        reject(nav['marks'],broken,app)
    print(app,'navigation blanks and incorrect sensitivity rejected')
    with tempfile.TemporaryDirectory() as directory:
        folder=Path(directory)
        events=[]
        desk=SimpleNamespace(folder=folder,app=app,evidence=SimpleNamespace(
            entries=entries,record=lambda row,*args,**kwargs:events.append((row['detail'],args[-1]))))
        frame.save(folder/nav['first'])
        broken.save(folder/nav['last'])
        nav['record_failures'](desk,ValueError('View unavailable'))
        assert not events
        frame.save(folder/'StatusBarVisible-restored-posted.png')
        nav['record_failures'](desk,ValueError('wrong sensitivity'))
        assert events==[(row['detail'],'disabled') for row in buttons[:-1]]+[(buttons[-1]['detail'],'failed')]
        if app=='calc':
            frame.save(folder/nav['last'])
            for name in ('sheet-before','sheet-add-target','sheet-add-pressed'):
                frame.save(folder/(name+'.png'))
            events.clear()
            nav['record_failures'](desk,ValueError('interrupted after button press'))
            assert events[-1]==('add','blocked')
            frame.save(folder/'sheet-added.png')
            events.clear()
            nav['record_failures'](desk,ValueError('second tab absent'))
            assert events[-1]==('add','failed')
    print(app,'navigation failures separated from disabled and interrupted actions')


def workbook(names,dirty=False,mutation=None):
    from io import BytesIO
    from zipfile import ZipFile
    from xml.etree import ElementTree as ET
    def tag(name):
        prefix,local=name.split(':')
        return '{'+nav['docs']['ns'][prefix]+'}'+local
    root=ET.Element(tag('office:document-content'))
    sheet=ET.SubElement(ET.SubElement(root,tag('office:body')),tag('office:spreadsheet'))
    for i,name in enumerate(names):
        table=ET.SubElement(sheet,tag('table:table'),{tag('table:name'):name})
        if i==0 or dirty:
            for n in ('21','42'):
                cell=ET.SubElement(ET.SubElement(table,tag('table:table-row')),tag('table:table-cell'),
                                   {tag('office:value'):n,tag('office:value-type'):'float'})
                if n=='42':
                    cell.set(tag('table:formula'),'of:=[.A1]*2')
    if mutation:
        mutation(sheet)
    data=BytesIO()
    with ZipFile(data,'w') as out:
        out.writestr('mimetype','application/vnd.oasis.opendocument.spreadsheet')
        out.writestr('content.xml',ET.tostring(root))
    return data.getvalue()


names=['Sheet1','Sheet2']
nav['workbook'](workbook(names))
for invalid in (names[:1],names[::-1],names+['Sheet3']):
    reject(nav['workbook'],workbook(invalid))
reject(nav['workbook'],workbook(names,True))
print('Add Sheet archive requires exactly one new empty worksheet')


# Retain A1 and A2 while introducing errors outside the two-value check.
def extras(sheet):
    sheet[0].append(copy.deepcopy(sheet[0][1]))


def moved(sheet):
    sheet[1].append(sheet[0][1])
    sheet[0].remove(sheet[0][1])


for mutation in (extras,moved,
                 lambda s:s[0][0].set('{'+nav['docs']['ns']['table']+'}number-rows-repeated','2'),
                 lambda s:s[0][1][0].set('{'+nav['docs']['ns']['table']+'}number-columns-repeated','2'),
                 lambda s:s[0][0][0].set('{'+nav['docs']['ns']['table']+'}formula','of:=21')):
    reject(nav['workbook'],workbook(names,mutation=mutation))
    reject(nav['docs']['verify'],'calc',workbook(names[:1],mutation=mutation) if mutation!=moved
           else workbook(names,mutation=mutation))
assert nav['docs']['verify']('calc',workbook(names[:1]))=='21 and formula 42'
reject(nav['docs']['verify'],'calc',workbook(names))
print('Clipboard and Add reject extra cells, repetition, formulas and cross-sheet moves')
