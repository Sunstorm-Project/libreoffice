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
reverse=runpy.run_path(str(here/'exercise-reverse251.py'))
menu=runpy.run_path(str(here/'exercise-format-menu251.py'))
font=runpy.run_path(str(here/'exercise-font-effects251.py'))
ledger=runpy.run_path(str(here/'control-results251.py'))
key=test['key']
inventory=Path(sys.argv[1])
for app in ('writer','calc'):
    fixture=object.__new__(test['Formatting'])
    fixture.app=app
    launch=fixture.fixture_command()
    for name in ('saved','prepared','returned'):
        for initial in (False,True):
            command=launch(name,initial=initial)
            assert len(command.encode('ascii'))<256
            assert ('mkdir ' in command)==initial
            assert 'uuencode $p '+name+' >/dev/cua/a' in command
            assert command.endswith('|| echo document-failed $? >/dev/cua/a')
    try:
        fixture.shell('x'*256,'oversize')
    except ValueError as error:
        assert 'terminal input limit' in str(error)
    else:
        raise AssertionError('oversize terminal command accepted')
entries=list(ledger['rows'](inventory))


def fixture(app,change='',*,paired=False,second=False,nested=False,dialog=False,extended=False):
    root=ET.Element(key('office:document-content'))
    styles=ET.SubElement(root,key('office:automatic-styles'))
    body=ET.SubElement(root,key('office:body'))
    writer=app=='writer'
    mime='text' if writer else 'spreadsheet'
    page=ET.SubElement(body,key('office:'+mime))
    if not writer:
        page=ET.SubElement(page,key('table:table'))
        if change in ('column','row','unknown'):
            ET.SubElement(page,key('table:table-column'),{
                key('table:default-cell-style-name'):'s302' if change=='column' else 'missing'})
    commands=(menu if nested else test)['plan'](app)
    formats=test['cases'][app]
    if extended:
        commands=menu['plan'](app,True)
        formats={**formats,**menu['MenuFormatting'].extra_properties}
    if dialog:
        commands=dialog.commands()
        formats={**formats,**dialog.extra_properties}
    if paired:
        commands=[None if second and undo else setup for setup,undo in reverse['schedule'](app)]
        formats=dict(formats,IncrementIndent=('fo:margin-left','0.2in'),
                     ParaspaceIncrease=('fo:margin-bottom','0.1cm'))
        if change=='missed reversal':
            commands[2]=commands[1]
        if change=='wrong twin':
            commands[1],commands[2]=commands[2],commands[1]
        if change=='unequal twins':
            commands[2]='Italic'
    for i,cmd in enumerate(commands):
        value=str(test['fixture_number'](i,cmd))
        if i==1 and change=='wrong value':
            value='999'
        if writer:
            item=ET.SubElement(page,key('text:p'))
            item.text=value
        else:
            row=ET.SubElement(page,key('table:table-row'))
            item=ET.SubElement(row,key('table:table-cell'),{
                key('office:value-type'):'float',key('office:value'):value})
            if change in ('column','row','unknown'):
                if cmd=='Bold':
                    if change=='row':
                        row.set(key('table:default-cell-style-name'),'s302')
                else:
                    item.set(key('table:style-name'),'Default')
        if i==0 and change=='leak':
            cmd='Bold'
        if not cmd or (i==1 and change=='missing'):
            continue
        prop,want=formats[cmd]
        family='table-cell'
        group='text'
        if prop in ('fo:text-align','fo:margin-left','fo:margin-bottom'):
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
        if cmd!='Bold' or change not in ('column','row','unknown'):
            item.set(key(('text' if writer else 'table')+':style-name'),'s'+value)
        style=ET.SubElement(styles,key('style:style'),{
            key('style:family'):family,key('style:name'):'s'+value})
        if want=='general':
            if change.startswith('shared '):
                style.set(key('style:data-style-name'),'GeneralFixture')
            if change=='general stuck':
                style.set(key('style:data-style-name'),'missing')
            continue
        if prop.startswith('number:'):
            name='N'+value
            style.set(key('style:data-style-name'),name)
            fmt=ET.SubElement(styles,key(prop),{key('style:name'):name})
            item.set(key('office:value-type'),want)
            if want in ('decimal','grouped','scientific'):
                item.set(key('office:value-type'),'float')
                if want=='scientific':
                    ET.SubElement(fmt,key('number:scientific-number'),{
                        key('number:min-exponent-digits'):'0' if change=='no exponent' else '2'})
                else:
                    number=ET.SubElement(fmt,key('number:number'))
                    if change!='ungrouped' or want=='decimal':
                        number.set(key('number:grouping'),'true')
                    digits='2' if want=='decimal' else '0'
                    number.set(key('number:decimal-places'),'1' if change=='wrong decimals' else digits)
                    number.set(key('number:min-decimal-places'),'1' if change=='optional decimals' else digits)
                    text=value+'.00' if want=='decimal' else f'{int(value):,}'
                    ET.SubElement(item,key('text:p')).text=value if change=='wrong display' else text
            elif want=='time':
                del item.attrib[key('office:value')]
                hours=24*int(value)+(change=='time shift')
                item.set(key('office:time-value'),f'PT{hours}H0M0S')
                for part in ('hours','minutes','seconds'):
                    ET.SubElement(fmt,key('number:'+part))
            elif want=='date':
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
            props=ET.SubElement(style,key('style:'+group+'-properties'),{key(prop):want})
            if cmd=='UnderlineDouble' and change!='missing stroke':
                props.set(key('style:text-underline-style'),'solid')
                if change=='single':
                    props.set(key(prop),'single')
    buf=BytesIO()
    with ZipFile(buf,'w') as out:
        if change.startswith('shared '):
            shared=ET.Element(key('office:document-styles'))
            group='automatic-styles' if change=='shared wrong scope' else 'styles'
            common=ET.SubElement(shared,key('office:'+group))
            fmt=ET.SubElement(common,key('number:number-style'),{key('style:name'):'GeneralFixture'})
            normal=ET.SubElement(fmt,key('number:number'),{key('number:min-integer-digits'):'1'})
            if change=='shared fixed':
                normal.set(key('number:decimal-places'),'0')
            if change=='shared suffix':
                ET.SubElement(fmt,key('number:text')).text='kg'
            if change=='shared collision':
                styles.append(fmt)
            out.writestr('styles.xml',ET.tostring(shared))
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
    if app=='calc':
        for source in ('column','row'):
            assert test['effects'](app,fixture(app,source))==expected
        rejected(test['effects'],app,fixture(app,'unknown'))
    for change in ['leak','wrong value']+(['partial'] if app=='writer' else
                                           ['wrong date','broken link','missing percent']):
        rejected(test['effects'],app,fixture(app,change))
    assert test['effects'](app,fixture(app,'missing'))[1]==[]
    obj=object.__new__(ledger['Evidence'])
    obj.entries=entries
    obj.app=app
    if app=='writer':
        dialog=object.__new__(font['FontEffects'])
        def inspected(change):
            return test['effects'](app,fixture(app,change,dialog=dialog),
                                   commands=dialog.commands(),extra=dialog.extra_properties)
        assert inspected('')=={1:['outlinecb'],2:['shadowcb'],4:['outlinecb'],5:['shadowcb']}
        assert inspected('missing')[1]==[]
        for change in ('leak','partial','wrong value'):
            rejected(inspected,change)
        for name in dialog.extra_properties:
            obj.resolve(font['page'],'',name)
        obj.resolve(font['page'],'','individualwordscb')
        for action in ('reset','ok'):
            obj.resolve(font['dialog'],'',action)
        print('Writer character options, OK, saved effects and guard checks')
    commands=menu['plan'](app)
    def nested_effects(change):
        return test['effects'](app,fixture(app,change,nested=True),commands=commands)
    assert nested_effects('')=={i:[cmd] for i,cmd in enumerate(commands) if cmd}
    assert nested_effects('missing')[1]==[]
    for change in ('leak','wrong value','partial' if app=='writer' else 'wrong date'):
        rejected(nested_effects,change)
    parents=menu['groups'][app]
    assert len({menu['parent_keys'][p] for p in parents})==len(parents)
    for parent,items in parents.items():
        assert len({menu['leaf_keys'][cmd] for cmd in items})==len(items)
        for cmd in items:
            leaf=menu['alias'].get(cmd,cmd)
            entry=obj.resolve('modules/s'+app+'/menubar/menubar.xml','.uno:'+leaf)
            assert entry['kind']=='item' and entry['parents']==['.uno:FormatMenu','.uno:'+parent]
    print(app,len(commands)-3,'nested formatting targets, routes and altered styles')
    extended=menu['plan'](app,True)
    def extended_effects(change):
        return test['effects'](app,fixture(app,change,extended=True),commands=extended,
                               extra=menu['MenuFormatting'].extra_properties)
    assert extended_effects('')=={i:[cmd] for i,cmd in enumerate(extended) if cmd}
    assert extended_effects('single')[extended.index('UnderlineDouble')]==['Underline']
    rejected(extended_effects,'missing stroke')
    for cmd in set(extended)-set(commands):
        entry=obj.resolve('modules/s'+app+'/menubar/menubar.xml','.uno:'+cmd)
        parent='NumberFormatMenu' if cmd.startswith('NumberFormat') else 'FormatTextMenu'
        assert entry['kind']=='item' and entry['parents']==['.uno:FormatMenu','.uno:'+parent]
    if app=='calc':
        items=[r['command'] for r in entries if r['app']=='calc' and r['area']=='menubar'
               and r['parents']==['.uno:FormatMenu','.uno:NumberFormatMenu'] and r['kind']=='item']
        assert sorted(items)==sorted('.uno:'+cmd for cmd in menu['extended'][app]['NumberFormatMenu'])
        assert extended_effects('shared general')==extended_effects('')
        for change in ('shared wrong scope','shared collision','shared fixed','shared suffix','optional decimals','wrong display'):
            rejected(extended_effects,change)
        for change in ('wrong decimals','no exponent','ungrouped','time shift','general stuck'):
            rejected(extended_effects,change)
    print(app,len(extended)-3,'extended menu targets and double underline distinction')
    for cmd in test['cases'][app]:
        entry=obj.resolve('modules/s'+app+'/toolbar/'+test['bars'][app]+'.xml','.uno:'+cmd,'native')
    print(app,len(expected),'format targets, control rows and altered style checks')
    verify=reverse['verify']
    for second in (False,True):
        def inspect(change):
            return verify(app,fixture(app,change,paired=True,second=second),second)[1]
        assert not inspect('')
        for change in ('leak','wrong value'):
            rejected(inspect,change)
        if second:
            assert set(inspect('missed reversal'))=={2}
            assert set(inspect('wrong twin'))=={1,2}
        else:
            assert set(inspect('unequal twins'))=={2}
            assert set(inspect('missing'))=={1,2}
    for pair in reverse['pairs'](app):
        for action in pair:
            bar='standardbar' if app=='calc' and action=='ResetAttributes' else test['bars'][app]
            obj.resolve('modules/s'+app+'/toolbar/'+bar+'.xml','.uno:'+action,'native')
    print(app,'paired setup, reverse, wrong twin and guard checks')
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
