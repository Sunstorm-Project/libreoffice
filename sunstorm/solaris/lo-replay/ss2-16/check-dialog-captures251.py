# SPDX-License-Identifier: MPL-2.0
"""Replay 748 originals without changing any guest verdicts or artifacts."""
from pathlib import Path
from PIL import Image
import json
import runpy
import sys

here=Path(__file__).resolve().parent
n,icons=map(Path,sys.argv[1:3])
choices=runpy.run_path(str(here/'exercise-toolbar-choice251.py'))
palette=runpy.run_path(str(here/'exercise-palette251.py'))
tools=choices['tools']


def reject(fn,*args,**kwargs):
    try:
        fn(*args,**kwargs)
    except ValueError:
        return
    raise AssertionError('damaged or incorrect control accepted')


def check_character_layouts(lab,live):
    fonts=runpy.run_path(str(here/'exercise-font-effects251.py'))
    target=fonts['target']
    preview=fonts['selection_preview']
    for i in (1,2):
        folder=lab/'check736/panel-color'
        with Image.open(folder/f'color{i}-dialog.png') as frame:
            assert tools['character_preview'](frame)
            assert tools['character_cancel'](frame)==(545,798)
        with Image.open(folder/f'color{i}-target-cancel.png') as frame:
            assert tools['character_cancel'](frame)==(545,798)
    for name in ('writer','writer-second'):
        folder=lab/'check742'/name/'character'
        for cmd,value in [('outlinecb',302),('shadowcb',303),('outlinecb',305),('shadowcb',306)]:
            with Image.open(folder/f'{cmd}-{value}-before.png') as frame:
                assert preview(frame,value) and not preview(frame,value+1)
                assert tools['disabled_captions'](frame)
                point=target(frame,cmd)
                assert point==fonts['buttons'][cmd][0]
                assert not fonts['FontEffects'].checked(frame,*point)
                assert not fonts['styled_preview'](frame,cmd,value)
                plain=frame.copy()
                for rect in [(332,688,390,706),(332,742,821,756),(566,670,588,698)]:
                    damaged=frame.copy()
                    damaged.paste((174,178,195),rect)
                    assert not preview(damaged,value)
                # Translate the whole dialog, retaining title, action
                # anchors, all bevels and the actual selected text.
                moved=Image.new('RGB',frame.size)
                moved.paste(frame.crop((316,109,845,820)),(344,127))
                assert preview(moved,value)
                assert target(moved,cmd)==(point[0]+28,point[1]+18)
                assert target(moved,'ok')==(478,816)
            with Image.open(folder/f'{cmd}-{value}-checked.png') as marked:
                assert fonts['FontEffects'].checked(marked,*point)
                assert fonts['styled_preview'](marked,cmd,value)
                assert not fonts['styled_preview'](marked,cmd,value+3 if value<305 else value-3)
                stale=marked.copy()
                x,y,end=tools['preview_paper'](marked)
                box=(x,y,end,y+124)
                stale.paste(plain.crop(box),box)
                assert fonts['FontEffects'].checked(stale,*point)
                assert not fonts['styled_preview'](stale,cmd,value)
                stale.paste((174,178,195),box)
                assert not fonts['styled_preview'](stale,cmd,value)
                if cmd=='outlinecb':
                    assert not preview(marked,value)
                    with Image.open(folder/f'{cmd}-{value}-reset.png') as restored:
                        assert preview(restored,value)
                        assert not fonts['styled_preview'](restored,cmd,value)
    paragraphs=runpy.run_path(str(here/'exercise-clipboard251.py'))['original_paragraphs']
    for route in ('clipboard','clipboard-menu'):
        with Image.open(live/'writer'/route/'edited.png') as clean:
            assert paragraphs(clean) is None
            blink=clean.copy()
            blink.paste((0,0,0),(294,237,296,254))
            assert paragraphs(blink) is None
            for x in (294,295):
                stale=blink.copy()
                stale.paste((0,0,0),(x,220,x+1,236))
                assert paragraphs(stale)=='stale pixels beside first paragraph'
            blink.paste((255,255,255),(295,237,296,254))
            assert paragraphs(blink)=='partial second-line caret'
        with Image.open(live/'writer'/route/'intact1.png') as partial:
            assert paragraphs(partial)=='partial second-line caret'
        with Image.open(live/'writer'/route/'duplicate1-inserted.png') as changed:
            assert paragraphs(changed)=='changed paragraph pixels'
    with Image.open(live/'writer/character/outlinecb-302-before.png') as clipped:
        assert tools['disabled_captions'](clipped)
        assert not preview(clipped,302) and not tools['character_preview'](clipped)
        assert tools['preview_paper'](clipped) is None
        for cmd,expect in [('individualwordscb',(172,490)),('hiddencb',(472,553)),
                           ('outlinecb',(381,590)),('shadowcb',(471,590)),
                           ('ok',(153,732)),('reset',(68,732))]:
            assert target(clipped,cmd)==expect
            broken=clipped.copy()
            x,y=expect
            left=x-12 if cmd in ('reset','ok') else x+16
            broken.paste((255,0,0),(left,y-5,left+14,y+4))
            reject(target,broken,cmd)
    print('Verified Character captions, selection, navigation and clipping on 736, 742 and 758')


if len(sys.argv)>5:
    check_character_layouts(n.parent.parent,Path(sys.argv[5]))


def check_revision_properties(data):
    from io import BytesIO
    from zipfile import ZipFile
    from xml.etree import ElementTree as ET
    # Give the first Cancel target its own style without changing its
    # visible properties. Verify real differences still fail the check.
    from copy import deepcopy
    ns=choices['ns']
    key=choices['key']
    for attr,value in [('{http://openoffice.org/2009/office}paragraph-rsid','1a2B3c4D'),
                       ('{http://openoffice.org/2009/office}rsid','broken'),
                       ('{urn:unrelated}paragraph-rsid','12345678'),
                       (key('fo:color'),'#123456'),(key('fo:font-size'),'19pt')]:
        changed=BytesIO()
        with ZipFile(BytesIO(data)) as src,ZipFile(changed,'w') as out:
            for member in src.infolist():
                body=src.read(member)
                if member.filename=='content.xml':
                    doc=ET.fromstring(body)
                    row=doc.findall('office:body/office:text/text:p',ns)[1]
                    styles=doc.find('office:automatic-styles',ns)
                    original,=[s for s in styles if s.get(key('style:name'))==row.get(key('text:style-name'))]
                    copy=deepcopy(original)
                    copy.set(key('style:name'),'CancelProbe')
                    row.set(key('text:style-name'),'CancelProbe')
                    copy.find('style:text-properties',ns).set(attr,value)
                    styles.append(copy)
                    body=ET.tostring(doc)
                out.writestr(member,body)
        if value=='1a2B3c4D':
            assert choices['check']('writer',changed.getvalue())==choices['check']('writer',data)
        else:
            reject(choices['check'],'writer',changed.getvalue())


check_revision_properties((n/'writer/selectors/returned.odt').read_bytes())


def check_page_field(root):
    from io import BytesIO
    from zipfile import ZipFile
    folder=root/'writer/popup'
    check=palette['page_number_ink']
    saved=(folder/'saved.odt').read_bytes()
    assert saved==(folder/'returned.odt').read_bytes()
    assert palette['verify']('writer',saved)=='page number field'
    for step in ('popup-effect','saved-before-close','reopen-ready','returned-before-close'):
        with Image.open(folder/(step+'.png')) as f:
            check(f)
            for box in [(294,237,301,254),(301,237,302,239),(259,224,289,232)]:
                broken=f.copy()
                broken.paste((255,0,0),box)
                reject(check,broken)
    with Image.open(folder/'popup-before.png') as f:
        reject(check,f)
    for replacement in (b'1',b'<text:page-number text:select-page="next">1</text:page-number>',
                        b'<text:page-number text:select-page="current"></text:page-number>1'):
        changed=BytesIO()
        with ZipFile(BytesIO(saved)) as src, ZipFile(changed,'w') as out:
            for member in src.infolist():
                data=src.read(member)
                if member.filename=='content.xml':
                    original=b'<text:page-number text:select-page="current">1</text:page-number>'
                    assert data.count(original)==1
                    data=data.replace(original,replacement)
                out.writestr(member,data)
        reject(palette['verify'],'writer',changed.getvalue())


for sample_root in sys.argv[1:2]+sys.argv[3:5]:
    check_page_field(Path(sample_root))

for app,ext in [('writer','odt'),('calc','ods')]:
    folder=n/app/'selectors'
    returned=(folder/('returned.'+ext)).read_bytes()
    assert returned==(folder/('saved.'+ext)).read_bytes()
    assert len(choices['check'](app,returned))==len(choices['plan'](app))
    with Image.open(n/app/'history/history-list-Undo-Cancel-posted.png') as frame:
        assert choices['selector_title'](frame)=='Undo Actions'
        x,y=choices['response_point'](frame,'Cancel','Undo')
        assert choices['response_point'](frame,'Undo','Undo')==(x-90,y)
        reject(choices['response_point'],frame,'Cancel','Redo')
        broken=frame.copy()
        broken.paste((174,178,195),(x-26,y-7,x+26,y+8))
        reject(choices['response_point'],broken,'Cancel','Undo')
    for i in range(1,2 if app=='writer' else 3):
        folder=n/app/'choosers'
        case='save-as'+str(i)
        rows=json.loads((folder/(case+'-start.json')).read_text())
        (x,y),=next(r['centers'] for r in rows if r['command']=='.uno:Save')
        with Image.open(folder/(case+'-posted.png')) as frame:
            point=palette['first_row'](frame,(x+22,y),'Save As...',split=True)
            reject(palette['first_row'],frame,(x+22,y),'Save',split=True)
            assert point[1]>y

with Image.open(n/'writer/character/outlinecb-302-open-result.png') as frame:
    bounds=tools['character_page_bounds'](frame)
    assert bounds and bounds[3]-bounds[1]==158
    reject(tools['effects_tab'],frame,bounds)
    assert not tools['character_cancel'](frame)
for case in ('popup','save'):
    with Image.open(n/'draw'/case/'initial-opening.png') as frame:
        rows=list(tools['locate'](frame,icons,'draw'))
        assert len(rows)==46 and all(len(r['centers'])==1 for r in rows)
        assert len({tuple(r['centers'][0]) for r in rows})==46
        assert not any('drawingobjectbar' in r['source'] for r in rows)
        for name in ('SelectObject','GridVisible','BasicShapes.rectangle'):
            (x,y),=next(r['centers'] for r in rows if r['command']=='.uno:'+name)
            broken=frame.copy()
            broken.paste((174,178,195),(x-8,y-8,x+8,y+8))
            assert any(not r['centers'] for r in tools['locate'](broken,icons,'draw'))
print('748 archives, history buttons, Save As panes, collapsed notebook and Draw toolbar contexts verified offline')

if len(sys.argv)>3:
    with Image.open(Path(sys.argv[3])/'writer/character/outlinecb-302-open-result.png') as frame:
        bounds=tools['character_page_bounds'](frame)
        # 749 captured the mouse over the text. Do not train the live
        # recognizer to click a partially obscured control.
        assert bounds
        reject(tools['effects_tab'],frame,bounds)
        assert not tools['character_preview'](frame)
        assert bounds[3]-bounds[1]>300

if len(sys.argv)>4:
    with Image.open(Path(sys.argv[4])/'writer/character/outlinecb-302-open-result.png') as frame:
        bounds=tools['character_page_bounds'](frame)
        assert bounds and tools['effects_tab'](frame,bounds)==(237,224)
        assert all(frame.getpixel((x,y))==(255,255,255)
                   for x in (42,580,1120) for y in (572,680))
        assert all(frame.getpixel((x,632))==(0,0,0) for x in (42,1120))
        broken=frame.copy()
        broken.paste((178,77,122),(550,182,635,196))
        assert tools['character_page_bounds'](broken) is None
        broken=frame.copy()
        broken.paste((174,178,195),(196,216,284,232))
        reject(tools['effects_tab'],broken,bounds)
        duplicate=frame.copy()
        duplicate.paste(frame.crop((168,212,284,237)),(450,212))
        reject(tools['effects_tab'],duplicate,bounds)
    print('751 Font Effects tab identified and damaged or ambiguous labels rejected')

if len(sys.argv)>3:
    history=runpy.run_path(str(here/'exercise-history251.py'))['writer_history_line']
    folder=Path(sys.argv[3])/'writer/history'
    for name,value in [('toolbarUndo1-before','12345'),('toolbarUndo1-after','empty'),
                       ('menuUndo1-after','empty'),('history-list-Undo-Cancel-start','12345'),
                       ('history-list-Undo-Cancel-result','12345')]:
        with Image.open(folder/(name+'.png')) as frame:
            assert history(frame)==value
            damaged=frame.copy()
            damaged.putpixel((320,228),(0,0,0))
            assert history(damaged) is None
            if value=='12345':
                damaged=frame.copy()
                damaged.paste((255,255,255),(287,222,295,237))
                assert history(damaged) is None
    print('749 Writer history states and changed glyph rejection verified')

if len(sys.argv)>3:
    draw=Path(sys.argv[3])/'draw'
    order=runpy.run_path(str(here/'exercise-draw-order251.py'))
    shapes=order['docs']['shapes']
    with Image.open(draw/'effects/drawingobjectbar-grid-before.png') as frame:
        rows=list(tools['locate'](frame,icons,'draw'))
        assert shapes['object_bar_state'](rows)=='hidden'
        assert tools['words'](frame,(5,29,700,52)).split()[:4]==['File','Edit','View','Insert']
        assert shapes['object_bar_state'](rows[:-1])=='unexpected'
        assert shapes['object_bar_state'](rows+[rows[0]])=='ambiguous'
        rows[0]['centers']=[]
        assert shapes['object_bar_state'](rows)=='incomplete'
    with Image.open(draw/'layers/one-line.png') as first, Image.open(draw/'layers/second-page.png') as second:
        first=first.crop(order['page'])
        second=second.crop(order['page'])
        assert order['two_segments'](first,second)
        assert not order['two_segments'](first,first)
        for color in ((255,255,255),(255,0,0)):
            damaged=second.copy()
            damaged.putpixel((272,307),color)
            assert not order['two_segments'](first,damaged)
        damaged=second.copy()
        damaged.paste((255,255,255),(134,224,250,340))
        assert not order['two_segments'](first,damaged)
    print('749 Draw visibility, recoloured endpoint and missing stroke rejection verified')

    cascade=runpy.run_path(str(here/'exercise-cascades251.py'))
    menus=cascade['top']
    if len(sys.argv)>4:
        for editor,cmd,index in [('writer','Bold',0),('calc','Bold',0),('calc','NumberFormatCurrency',2)]:
            folder=Path(sys.argv[5])/editor/'drag' if len(sys.argv)>5 else Path(sys.argv[4])/editor/'drag'
            images=sorted(folder.glob('drag-'+cmd+'-*-cascade.png'))
            if not images:
                raise ValueError(('missing archived submenu',editor,cmd))
            for image in images:
                prefix=image.name.removesuffix('-cascade.png')
                with Image.open(folder/(prefix+'-before.png')) as before:
                    span=menus['headings'](editor,before)[4]
                with Image.open(folder/(prefix+'-parent.png')) as parent, Image.open(image) as posted:
                    left,right,ys=cascade['targets'](parent,span)
                    box=cascade['child'](posted,left,right,ys[index])
                    reject(cascade['child'],parent,left,right,ys[index])
                    reject(cascade['child'],posted,left,right,ys[index+1])
                    erased=posted.copy()
                    erased.paste((174,178,195),box)
                    reject(cascade['child'],erased,left,right,ys[index])
                    erased=posted.copy()
                    erased.paste((174,178,195),(right-16,ys[index]-5,right-8,ys[index]+5))
                    reject(cascade['child'],erased,left,right,ys[index])
                    # Geometry fixtures only. Reuse actual pixels, shift the
                    # parent and put the same child on its other side.
                    l,t,r,b=box
                    pane=posted.crop(box)
                    x=540
                    end=x+right-left
                    row=ys[index]
                    for shift in (0,900-b+20):
                        fixture=Image.new('RGB',posted.size,cascade['base'])
                        fixture.paste(posted.crop((left,row-8,right,row+8)),(x,row+shift-8))
                        top=min(t+shift,900-pane.height)
                        leftbox=(x+5-pane.width,top,x+5,top+pane.height)
                        fixture.paste(pane,leftbox)
                        assert cascade['child'](fixture,x,end,row+shift)==leftbox
                        broken=fixture.copy()
                        broken.putpixel((leftbox[0],top+10),cascade['base'])
                        reject(cascade['child'],broken,x,end,row+shift)
                        fixture.paste(pane,(end-5,top))
                        reject(cascade['child'],fixture,x,end,row+shift)
                    empty=posted.copy()
                    empty.paste(cascade['base'],(l+2,t+2,r-2,b-2))
                    for j in range(t+15,b-5,24):
                        empty.paste(cascade['shadow'],(l+3,j,r-3,j+1))
                        empty.paste(cascade['light'],(l+3,j+1,r-3,j+2))
                    reject(cascade['child'],empty,left,right,row)
                    empty.paste((0,0,0),(l+24,t+6,l+44,t+7))
                    reject(cascade['child'],empty,left,right,row)
        print('Checked real cascades and synthetic left, shifted, ambiguous and empty panes')
    root=Path(sys.argv[3])
    controls=[json.loads(s) for s in (root/'controls.jsonl').read_text().splitlines()]
    for app in menus['titles']:
        source=f'modules/s{app}/menubar/menubar.xml'
        installed=[r['command'] for r in controls if r['app']==app and r['kind']=='cascade'
                   and r['control'].rsplit('#',1)[0]==source and not r['parents']]
        assert installed==menus['commands'](app)
        with Image.open(root/app/'document/initial-ready.png') as frame:
            bands=menus['headings'](app,frame)
            assert len(bands)==len(installed)
            for span in bands:
                reject(menus['pane'],frame,span)
                broken=frame.copy()
                broken.paste((255,255,255),(span[0],32,span[1]+1,49))
                reject(menus['headings'],app,broken)
        cases=[(1,'shape-menu/ellipse-menu-undo-menu.png')] if app=='draw' else [
               (1,'history/menuUndo1-menu.png'),(4,'drag/drag-Bold-302-parent.png')]
        for index,path in cases:
            with Image.open(root/app/path) as posted:
                left=menus['pane'](posted,bands[index])
                for j,span in enumerate(bands):
                    if j!=index:
                        reject(menus['pane'],posted,span)
                empty=posted.copy()
                empty.paste((174,178,195),(left+2,55,left+105,94))
                reject(menus['pane'],empty,bands[index])
    if len(sys.argv)>5:
        for app,save in [('writer',303),('calc',303),('draw',261)]:
            folder=Path(sys.argv[5])/app/'headings'
            with Image.open(folder/'headings.png') as frame:
                spans=menus['headings'](app,frame)
            for index,heading in enumerate(('PickList','EditMenu')):
                with Image.open(folder/f'post-{heading}-posted.png') as frame:
                    left=menus['pane'](frame,spans[index])
                    for i,other in enumerate(spans):
                        if i!=index:
                            reject(menus['pane'],frame,other)
                    if index==0:
                        chooser=runpy.run_path(str(here/'exercise-chooser251.py'))
                        locate=chooser['file_row']
                        for key,y in [('open',85),('save',save),('save-as',save+21)]:
                            assert locate(frame,spans[0],key,menus['pane'])==y
                            area=(25,y-9,165,y+10)
                            caption=frame.crop(area)
                            changed=frame.copy()
                            changed.paste((174,178,195),area)
                            reject(locate,changed,spans[0],key,menus['pane'])
                            changed.paste(caption,(25,181))
                            assert locate(changed,spans[0],key,menus['pane'])==190
                            changed.paste(caption,area)
                            reject(locate,changed,spans[0],key,menus['pane'])
                            disabled=caption.point(lambda p:93 if p==0 else p)
                            changed=frame.copy()
                            changed.paste(disabled,area)
                            reject(locate,changed,spans[0],key,menus['pane'])
                    if index==1:
                        assert left==50
                        for key in chooser['file_labels']:
                            reject(chooser['file_row'],frame,spans[0],key,menus['pane'])
                        for shade in ((93,96,105),(220,222,229)):
                            broken=frame.copy()
                            for y in range(55,94):
                                for x in range(left+13,left+102):
                                    if broken.getpixel((x,y))==shade:
                                        broken.putpixel((x,y),(174,178,195))
                            reject(menus['pane'],broken,spans[index])
    # Simulated command records exercise the join only. Keep them outside
    # the guest ledger. A toolbar command with the same URL cannot count.
    import tempfile
    verify_session=runpy.run_path(str(here/'exercise-session251.py'))['verify']
    chooser=runpy.run_path(str(here/'exercise-chooser251.py'))
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        (tmp/'controls.jsonl').symlink_to((root/'controls.jsonl').resolve())
        for app in menus['titles']:
            folder=tmp/app/'front-panel'
            folder.parent.mkdir()
            folder.symlink_to((root/app/'front-panel').resolve())
            out=tmp/app/'choosers/observations.jsonl'
            out.parent.mkdir()
            captured=list(map(json.loads,(root/app/'choosers/observations.jsonl').read_text().splitlines()))
            events=list(captured)
            source=f'modules/s{app}/menubar/menubar.xml'
            for key,cmd in [('open',chooser['commands'][app]),('save','.uno:Save'),('save-as','.uno:SaveAs')]:
                name='file-'+key
                item,=[r for r in controls if r['control'].rsplit('#',1)[0]==source and
                       r['parents']==['.uno:PickList'] and r['command']==cmd]
                for suffix in ('','-cancel'):
                    event,=[e for e in captured if e['case']==key+'1'+suffix]
                    row=dict(event,case=name+suffix)
                    if not suffix:
                        row.update(control=item['control'],artifacts={name+'-menu.png':'mock'})
                    events.append(row)
            def verify_rows(rows):
                out.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                verify_session(folder,app,'front-panel')
            verify_rows(events)
            reject(verify_rows,captured)
            for i,wrong in [(-6,dict(control=captured[0]['control'])),(-5,dict(observed='changed')),
                            (-4,dict(artifacts={})),(-2,dict(command='.uno:Save'))]:
                bad=events.copy()
                bad[i]=dict(events[i],**wrong)
                reject(verify_rows,bad)
    print('Verified File menu routes with simulated evidence, rejected toolbar substitutions')
    print('Checked all three main bars, captured Edit and Format panes and damaged or wrong targets')

# A correct archive or a later repaint must never turn stale text into
# a successful Writer session. Exercise both secondary outcomes.
from unittest.mock import patch
driver=runpy.run_path(str(here/'exercise-history251.py'))
history_class=driver['History']
desk=object.__new__(history_class)
for save_error in (None,ValueError('incorrect archive')):
    failure=ValueError('missing second paragraph')
    def round_trip(self):
        self.history_failure=failure
        if save_error:
            raise save_error
    with patch.object(driver['docs']['Documents'],'run_document',round_trip):
        try:
            desk.run_document()
        except ValueError as error:
            assert error is failure and error.__cause__ is save_error
        else:
            raise AssertionError('late paint failure suppressed')

for app,stage,failed_paint in [('writer','saved',True),('writer','saved',False),
                               ('writer','returned',True),('calc','saved',True)]:
    events=[]
    desk.app=app
    desk.history_failure=failure if failed_paint else None
    desk.editor=lambda frame: events.append(frame)
    desk.send=lambda cmd,delay: events.append(cmd)
    with patch.object(driver['docs']['Documents'],'close_file',return_value=b'archive') as close:
        assert desk.close_file(stage,timeout=91)==b'archive'
        close.assert_called_once_with(stage,timeout=91)
    expected=[]
    if app=='writer' and stage=='saved' and failed_paint:
        expected=['history-post-save']
        for key in ('shift-home','ctrl-end','ctrl-home','ctrl-shift-end','right'):
            expected.extend(['sendkey '+key,'history-probe-'+key])
        assert desk.history_failure is failure
    assert events==expected,events

if len(sys.argv)>4:
    captures=Path(sys.argv[4])/'writer'
    with Image.open(captures/'history/history-result-blink2.png') as failed:
        ink=driver['writer_ink'](failed)
        assert ink['first']>60 and ink['second']==0 and ink['end_column']==2 and ink['last_visible_row']==238,ink
        assert not driver['visible_second_caret'](failed)
    with Image.open(captures/'document/save-pressed.png') as frame:
        assert driver['visible_second_caret'](frame)
        for y in range(237,254):
            broken=frame.convert('RGB')
            broken.putpixel((294,y),(255,255,255))
            assert not driver['visible_second_caret'](broken)
        broken=frame.convert('RGB')
        broken.paste((255,255,255),(257,241,292,251))
        assert not driver['visible_second_caret'](broken)
    for name in ('return-scroll/delay0.png','document/edited.png'):
        with Image.open(captures/name) as success:
            ink=driver['writer_ink'](success)
            assert ink['first']>60 and ink['second']>60 and ink['last_visible_row']>=250,ink
    choices=runpy.run_path(str(here/'exercise-font-choices251.py'))
    with Image.open(Path(sys.argv[4])/'writer/character/outlinecb-302-open-result.png') as frame:
        for name in choices['controls']:
            x,y,left=choices['locate'](frame,name)
            reject(choices['popup'],frame,frame,left,y)
            broken=frame.copy()
            broken.paste((255,255,255),(x-6,y-6,x+6,y+6))
            reject(choices['locate'],broken,name)
            if name=='cbWestLanguage':
                shifted=broken.copy()
                arrow=frame.crop((x-8,y-9,x+8,y+9))
                shifted.paste(arrow,(x+204,y-9))
                assert choices['locate'](shifted,name)==(x+212,y,left)
                shifted.paste(arrow,(x-8,y-9))
                reject(choices['locate'],shifted,name)
    with Image.open(Path(sys.argv[3])/'writer/history/menuUndo1-menu.png') as pane:
        with Image.open(Path(sys.argv[3])/'writer/document/initial-ready.png') as before:
            assert choices['popup'](before,pane,50,41)[0]==50
            reject(choices['popup'],before,pane,119,41)
    print('Verified three Western arrows, damaged controls and native menu borders')

if len(sys.argv)>4:
    chooser=runpy.run_path(str(here/'exercise-chooser251.py'))['identify']
    for app in ('writer','calc','draw'):
        for name,action in [('open','Open'),('save','Save'),('save-as','Save')]:
            for i in (1,2):
                with Image.open(Path(sys.argv[3])/app/'choosers'/f'{name}{i}-dialog.png') as f:
                    assert chooser(f,action)==(285,686)
    with Image.open(Path(sys.argv[4])/'writer/choosers/open1-dialog.png') as f:
        assert chooser(f,'Open')==(285,682)
        reject(chooser,f,'Save')
        for rect in [(530,229,630,248),(241,667,329,697),(154,453,235,485)]:
            changed=f.copy()
            changed.paste((174,178,195),rect)
            reject(chooser,changed,'Open')
    print('Verified CDE Open and Save titles at both captured dialog heights')

if len(sys.argv)>4:
    io=runpy.run_path(str(here/'exercise-file-io251.py'))
    locate=io['filename_field']
    for app in ('writer','calc','draw'):
        for verb in ('open','save'):
            with Image.open(Path(sys.argv[3])/app/'choosers'/(verb+'1-dialog.png')) as f:
                assert locate(f,verb.title())==(250,474)
                damaged=f.copy()
                damaged.paste((174,178,195),(249,461,350,462))
                reject(locate,damaged,verb.title())
    with Image.open(Path(sys.argv[4])/'writer/choosers/open1-dialog.png') as f:
        assert locate(f,'Open')==(250,473)
    print('Verified file name focus on all editors, both heights and rejected missing input focus')

if len(sys.argv)>3:
    # Synthetic logs and real saved documents check the evidence gate
    # offline. Never add these observations to a guest coverage report.
    import tempfile
    from hashlib import sha256
    verify=runpy.run_path(str(here/'exercise-session251.py'))['verify']
    docs=runpy.run_path(str(here/'exercise-documents251.py'))
    old=Path(sys.argv[3])
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        source='fps/ui/explorerfiledialog.ui#'
        records=[json.loads(s) for s in (old/'controls.jsonl').read_text().splitlines()]
        buttons={r['detail']:r for r in records if r['control'].startswith(source)}
        (root/'controls.jsonl').write_text('\n'.join(json.dumps(row) for row in buttons.values()))
        for app,ext in docs['exts'].items():
            folder=root/app/'files'
            folder.mkdir(parents=True)
            archive=(old/app/'document'/('saved.'+ext)).read_bytes()
            returned=folder/('returned.'+ext)
            returned.write_bytes(archive)
            (folder/('saved.'+ext)).write_bytes(archive)
            stamp=sha256(archive).hexdigest()
            (folder/'files.json').write_text(json.dumps(dict(package='fixture',app=app,sha256=stamp,
                                                             content=docs['verify'](app,archive))))
            cases=(['draw-insert'] if app=='draw' else [])+[
                'choose-save','choose-save-accept','choose-open','choose-open-accept']
            events=[dict(case=case,package='fixture',app=app,outcome='effect') for case in cases]
            for e,name in zip(events[-3::2],('saved','returned')):
                e.update(control=buttons['open']['control'],artifacts={name+'.'+ext:stamp})
            log=folder/'observations.jsonl'
            original='\n'.join(json.dumps(e) for e in events)
            log.write_text(original)
            verify(folder,app,'files')
            returned.write_bytes(archive+b'changed')
            reject(verify,folder,app,'files')
            returned.write_bytes(archive)
            for broken in (original.replace(buttons['open']['control'],buttons['cancel']['control']),
                           original.replace('effect','cancelled',1),
                           original.replace(stamp,'0'*64,1),
                           original.rsplit('\n',1)[0]):
                log.write_text(broken)
                reject(verify,folder,app,'files')
    print('Checked ODF and button identity, cancellation, absent event and archive mismatch rejection')

if len(sys.argv)>4:
    sample=Path(sys.argv[4])
    verify_format=runpy.run_path(str(here/'exercise-session251.py'))['verify_format']
    for app,case in [('writer','format'),('writer','drag'),('writer','mnemonic'),('calc','format')]:
        verify_format(sample/app/case,app,case)
    # Build 751 predates the additional five Number Format commands.
    reject(verify_format,sample/'calc/drag','calc','drag')
    clip=runpy.run_path(str(here/'exercise-clipboard251.py'))
    draw=runpy.run_path(str(here/'exercise-shapes251.py'))
    for rel in ('writer/clipboard-menu/copy1-menu','calc/clipboard-menu/copy1-menu',
                'draw/shape-menu/line-no-redo-menu'):
        with Image.open(sample/(rel+'.png')) as frame:
            assert tools['edit_row'](frame,'SelectAll')==214
            broken=frame.copy()
            broken.paste((0,0,0),(142,212,148,216))
            reject(tools['edit_row'],broken,'SelectAll')
            broken.paste(frame.crop((65,204,172,224)),(65,238))
            assert tools['edit_row'](broken,'SelectAll')==248
            broken.paste(frame.crop((65,204,172,224)),(65,204))
            reject(tools['edit_row'],broken,'SelectAll')
    if len(sys.argv)>5:
        live=Path(sys.argv[5])/'calc/clipboard-menu'
        with Image.open(live/'all-before.png') as empty, Image.open(live/'all-visible.png') as marked:
            assert not clip['calc_data_selected'](empty)
            assert clip['calc_data_selected'](marked) and not clip['selection_state']('calc',marked)
            for pt in ((50,173),(10,174),(130,140),(50,186)):
                broken=marked.copy()
                broken.putpixel(pt,(255,255,255) if pt[1]!=186 else (204,204,204))
                assert not clip['calc_data_selected'](broken)
        with Image.open(sample/'calc/drag/drag-NumberFormatCurrency-312-cascade.png') as frame:
            formats=runpy.run_path(str(here/'exercise-format-menu251.py'))
            for cmd in formats['extended']['calc']['NumberFormatMenu']:
                x,y=formats['leaf_point']('calc','NumberFormatMenu',cmd,frame)
                broken=frame.copy()
                broken.paste((174,178,195),(468,y-9,626,y+9))
                reject(formats['leaf_point'],'calc','NumberFormatMenu',cmd,broken)
    for rel in ('cut1-selection','copy1-selection','restored2'):
        with Image.open(sample/'writer/clipboard-menu'/(rel+'.png')) as frame:
            assert not clip['selection_state']('writer',frame)
    with Image.open(sample/'calc/clipboard/copy2-undone.png') as frame:
        assert not clip['selection_state']('calc',frame)
        assert clip['formula_location'](frame)=='42 in A2'
        moved=frame.copy()
        moved.paste(frame.crop((78,167,116,181)),(78,183))
        reject(clip['formula_location'],moved)
        moved.paste((255,255,255),(78,167,116,181))
        assert clip['formula_location'](moved)=='42 in A3'
    with Image.open(sample/'calc/clipboard/copy2-pasted.png') as frame:
        reject(clip['formula_location'],frame)
    assert clip['Clipboard'].verify_saved('calc',(sample/'calc/clipboard/saved.ods').read_bytes())=='21 and formula 42'
    # Compare the second selection to the actual first paste. Its outer
    # antialiased edge is different from the original drag raster.
    for i,base in enumerate(('rectangle-after','rectangle1-restored'),1):
        with Image.open(sample/'draw/history'/(base+'.png')) as plain:
            with Image.open(sample/'draw/history'/f'rectangle{i}-selected.png') as selected:
                assert draw['rectangle_selection'](plain,selected)=='eight selection handles'
                reject(draw['rectangle_selection'],plain,plain)
                changed=selected.copy()
                changed.paste((255,255,255),(622,416,628,422))
                reject(draw['rectangle_selection'],plain,changed)
    print('Checked Select All, formula moves, stale copies and Draw handles against 751')

    # Synthesize the native wire format from every installed first level
    # row. This exercises identity and coverage joins, never dispatch.
    probe=runpy.run_path(str(here/'menu-observations251.py'))
    catalogue=list(map(json.loads,(sample/'controls.jsonl').read_text().splitlines()))
    for app in ('writer','calc','draw'):
        commands=menus['commands'](app)
        items=[r for r in catalogue if r['app']==app and r['area']=='menubar']
        stream=[]
        for idx,parents in enumerate([[]]+[[cmd] for cmd in commands],1):
            direct=[r for r in items if r['parents']==parents]
            stream.append(f'control251 menu 1 {idx:x} 0 {len(direct)}')
            for index,r in enumerate(direct):
                child=0
                if r['kind']=='cascade':
                    child=commands.index(r['command'])+2 if not parents else 1000*idx+index
                stream.append(f"control251 row {idx:x} {index} {index+1} {child:x} {index%2} 0 {probe['token'](r['command'])}")
            stream.append(f'control251 end {idx:x}')
        trace=('\n'.join(stream)+'\n').encode()
        result=probe['survey'](catalogue,app,trace,commands)
        assert not result['missing']
        assert [r['control'] for r in result['direct']]==[r['control'] for r in items if len(r['parents'])<=1]
        uncertain={key for r in result['unresolved'] for key in r['candidates']}
        assert {r['control'] for r in result['direct'] if r['states']==['not-observed']}==uncertain
        assert 'outcome' not in repr(result)
        print(app,len(result['direct']),'installed direct occurrences checked with mock events')
    # Preserve correct A1/A2 but add an unintended extra A3 in the archive.
    import io,zipfile
    data=io.BytesIO()
    with zipfile.ZipFile(sample/'calc/clipboard/saved.ods') as z,zipfile.ZipFile(data,'w') as out:
        for member in z.namelist():
            body=z.read(member)
            if member=='content.xml':
                assert body.count(b'</table:table>')==1
                body=body.replace(b'</table:table>',b'<table:table-row><table:table-cell office:value-type="float" office:value="42"/></table:table-row></table:table>')
            out.writestr(member,body)
    reject(clip['Clipboard'].verify_saved,'calc',data.getvalue())

    point=draw['toolbar_menu_point']
    with Image.open(sample/'draw/effects/bars-view.png') as first:
        with Image.open(sample/'draw/effects/bars-menu.png') as second:
            for frame,rect,label,x,y in [
                    (first,(91,55,270,320),'Toolbars',141,132),
                    (second,(216,55,750,862),'Line and Filling',416,530)]:
                assert point(frame,rect,label)==(x,y)
                damaged=frame.copy()
                damaged.paste((0,0,0),(x,y-4,x+7,y+2))
                reject(point,damaged,rect,label)
                moved=frame.copy()
                moved.paste(frame.crop((x-70,y-10,x+92,y+10)),(x-70,y+36))
                reject(point,moved,rect,label)
                moved.paste((174,178,195),(x-20,y-10,x+30,y+10))
                assert point(moved,rect,label)==(x,y+46)
            reject(point,first,(216,55,750,862),'Line and Filling')
            damaged=second.copy()
            damaged.paste((174,178,195),(343,125,345,839))
            reject(point,damaged,(216,55,750,862),'Line and Filling')
    print('Verified Toolbars and Line and Filling on 751 and rejected missing, duplicate and damaged rows')
