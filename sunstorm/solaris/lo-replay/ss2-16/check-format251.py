# SPDX-License-Identifier: MPL-2.0
"""Exercise the formatting oracle against generated XML, never guest credit."""
from contextlib import redirect_stdout,redirect_stderr
from datetime import date,timedelta
from io import BytesIO,StringIO
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

here=Path(__file__).resolve().parent
test=runpy.run_path(str(here/'exercise-format251.py'))
ledger=runpy.run_path(str(here/'control-results251.py'))
key=test['key']
inventory=Path(sys.argv[1])
entries=list(ledger['rows'](inventory))


def fixture(app,change=''):
    root=ET.Element(key('office:document-content'))
    styles=ET.SubElement(root,key('office:automatic-styles'))
    body=ET.SubElement(root,key('office:body'))
    writer=app=='writer'
    mime='text' if writer else 'spreadsheet'
    page=ET.SubElement(body,key('office:'+mime))
    if not writer:
        page=ET.SubElement(page,key('table:table'))
    for i,cmd in enumerate(test['plan'](app)):
        value=str(301+i)
        if i==1 and change=='wrong value':
            value='999'
        if writer:
            item=ET.SubElement(page,key('text:p'))
            item.text=value
        else:
            row=ET.SubElement(page,key('table:table-row'))
            item=ET.SubElement(row,key('table:table-cell'),{
                key('office:value-type'):'float',key('office:value'):value})
        if i==0 and change=='leak':
            cmd='Bold'
        if not cmd or (i==1 and change=='missing'):
            continue
        prop,want=test['cases'][app][cmd]
        family='table-cell'
        group='text'
        if prop=='fo:text-align':
            group='paragraph'
        if prop in ('style:vertical-align','fo:wrap-option'):
            group='table-cell'
        if writer:
            family=group
            if family=='text':
                item.text=None
                item=ET.SubElement(item,key('text:span'))
                item.text=value
                if i==1 and change=='partial':
                    item.text=value[:1]
                    item.tail=value[1:]
        item.set(key(('text' if writer else 'table')+':style-name'),'s'+value)
        style=ET.SubElement(styles,key('style:style'),{
            key('style:family'):family,key('style:name'):'s'+value})
        if prop.startswith('number:'):
            name='N'+value
            style.set(key('style:data-style-name'),name)
            fmt=ET.SubElement(styles,key(prop),{key('style:name'):name})
            item.set(key('office:value-type'),want)
            if want=='date':
                del item.attrib[key('office:value')]
                serial=int(value)+(change=='wrong date')
                item.set(key('office:date-value'),(date(1899,12,30)+timedelta(days=serial)).isoformat())
                for part in ('year','month','day'):
                    ET.SubElement(fmt,key('number:'+part))
            else:
                ET.SubElement(fmt,key('number:number'))
                if want=='currency':
                    item.set(key('office:currency'),'USD')
                    ET.SubElement(fmt,key('number:currency-symbol')).text='$'
                    if change=='broken link':
                        style.set(key('style:data-style-name'),'missing')
                elif change!='missing percent':
                    ET.SubElement(fmt,key('number:text')).text='%'
        else:
            if prop=='style:text-position':
                want+=' 58%'
            ET.SubElement(style,key('style:'+group+'-properties'),{key(prop):want})
    buf=BytesIO()
    with ZipFile(buf,'w') as out:
        out.writestr('content.xml',ET.tostring(root))
        out.writestr('mimetype','application/vnd.oasis.opendocument.'+mime)
    return buf.getvalue()


def rejected(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('accepted invalid evidence')


for app in test['cases']:
    expected={i:[cmd] for i,cmd in enumerate(test['plan'](app)) if cmd}
    assert test['effects'](app,fixture(app))==expected
    for change in ['leak','wrong value']+(['partial'] if app=='writer' else
                                           ['wrong date','broken link','missing percent']):
        rejected(test['effects'],app,fixture(app,change))
    assert test['effects'](app,fixture(app,'missing'))[1]==[]
    obj=object.__new__(ledger['Evidence'])
    obj.entries=entries
    obj.app=app
    for cmd in test['cases'][app]:
        entry=obj.resolve('modules/s'+app+'/toolbar/'+test['bars'][app]+'.xml','.uno:'+cmd,'native')
    print(app,len(expected),'format targets, control rows and altered style checks')
with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    obj.folder=folder
    obj.package=obj.inventory=ledger['digest'](inventory)
    for name in ('before.png','after.png','saved.ods'):
        (folder/name).write_text(name)
    obj.record(entry,'synthetic',cmd,cmd,'before.png','after.png','effect',artifacts=('saved.ods',))
    with redirect_stdout(StringIO()),redirect_stderr(StringIO()):
        args=inventory,inventory,[folder/'observations.jsonl']
        ledger['report'](*args)
        (folder/'saved.ods').write_text('changed')
        rejected(ledger['report'],*args)
print('Changed supporting artifact rejected')
