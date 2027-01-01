# SPDX-License-Identifier: MPL-2.0
"""Verify toolbar choices on selected paragraphs and numeric cells in the SS2 guest."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

fmt=runpy.run_path(str(Path(__file__).with_name('exercise-format251.py')))
tools=fmt['tools']
ns=dict(fmt['ns'],loext='urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0')
key=fmt['key']
choices={'CharFontName':('Font Name','Liberation Mono'),
         'FontHeight':('Font Size','17.5'),
         'StyleApply':('Paragraph Style','Title'),
         'Color':('Text Color','006699'),
         'CharBackColor':('Highlight Color','ff8000'),
         'BackgroundColor':('Background Color','ff8000')}


def plan(app):
    commands=['CharFontName','FontHeight','Color']
    commands+=['StyleApply','CharBackColor'] if app=='writer' else ['BackgroundColor']
    return [None]+[(cmd,response) for _ in range(2) for cmd in commands
                   for response in ('Cancel','Apply')]+[None]


def check(app,data):
    cases=plan(app)
    props=fmt['read_styles'](app,data,row_count=len(cases))
    with ZipFile(io.BytesIO(data)) as archive:
        root=ET.fromstring(archive.read('content.xml'))
    paragraphs=root.findall('office:body/office:text/text:p',ns)
    families={f.get(key('style:name')):f.get('{urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0}font-family','').strip("'")
              for f in root.findall('office:font-face-decls/style:font-face',ns)}
    # Writer exports full-paragraph character formatting as a derived
    # paragraph style. Compare its named parent and the direct properties,
    # never the per-document automatic style identifiers (P1, P2, ...).
    parents={s.get(key('style:name')):s.get(key('style:parent-style-name'))
             for s in root.findall('office:automatic-styles/style:style',ns)
             if s.get(key('style:family'))=='paragraph'}
    actual=[]
    for i,row in enumerate(props):
        font=row.get(key('style:font-name'))
        family=families.get(font,font)
        size=row.get(key('fo:font-size'))
        style=paragraphs[i].get(key('text:style-name')) if app=='writer' else None
        if style in parents:
            if not parents[style]:
                raise ValueError(('missing paragraph parent',style))
            style=parents[style]
        actual.append((family,size,style,row.get(key('fo:background-color')),row.get(key('fo:color'))))
    base=actual[0]
    if base!=actual[-1] or any(v in base for v in ('Liberation Mono','17.5pt','Title')):
        raise ValueError(('unexpected guard formatting',base,actual[-1]))
    for i,case in enumerate(cases):
        if not case:
            continue
        cmd,response=case
        family,size,style,background,color=actual[i]
        if response=='Cancel':
            valid=actual[i]==base
        elif cmd=='CharFontName':
            valid=family=='Liberation Mono' and size==base[1]
        elif cmd=='FontHeight':
            valid=size=='17.5pt' and family==base[0]
        elif cmd=='StyleApply':
            valid=style=='Title'
        elif cmd=='Color':
            valid=(color or '').lower()=='#006699' and color!=base[4] and actual[i][:4]==base[:4]
        else:
            valid=((background or '').lower()=='#ff8000' and background!=base[3]
                   and actual[i][:3]==base[:3] and color==base[4])
        if cmd in ('Color','CharBackColor','BackgroundColor') or response=='Cancel':
            excluded=set() if response=='Cancel' else {
                key('fo:color' if cmd=='Color' else 'fo:background-color')}
            # Writer exports CharTransparence as the inverse percentage
            # in loext:opacity (xmloff/source/text/txtprmap.cxx). Only
            # explicit full opacity equals this fixture's implicit default.
            opacity='{'+ns['loext']+'}opacity'
            if (app=='writer' and cmd=='Color' and response=='Apply'
                    and opacity not in props[0] and props[i].get(opacity)=='100%'):
                excluded.add(opacity)
            def remaining(row):
                return {k:v for k,v in row.items() if k not in excluded}
            valid=valid and remaining(props[i])==remaining(props[0])
        if not valid:
            raise ValueError(('incorrect selector effect',i,case,actual[i],base))
    return actual


def selector_bounds(frame):
    if frame.size!=(1152,900):
        raise ValueError('wrong selector desktop')
    active=(178,77,122)
    pixels=frame.load()
    xs=[x for x in range(220,932) if pixels[x,450]==active]
    if not xs:
        raise ValueError('no focused selector')
    left,right=min(xs),max(xs)
    if not left<576<right or right-left<180:
        raise ValueError('unexpected selector bounds')
    bottom=max(y for y in range(450,800) if pixels[left,y]==active)
    top=min(y for y in range(100,451) if pixels[left,y]==active)
    return left,top,right,bottom


def selector_title(frame):
    # Grid lines behind the dialog confuse full-window text recognition.
    left,top,right,_=selector_bounds(frame)
    return tools['words'](frame,(left+25,top+4,right-5,top+22)).strip()


def response_point(frame,response,action='Apply'):
    if action not in ('Apply','Undo','Redo') or response not in (action,'Cancel'):
        raise ValueError(('unknown response pair',action,response))
    # Match both button captions inside the active CDE dialog. The size
    # prompt has no list, so its action row is higher than the others.
    left,_,_,bottom=selector_bounds(frame)
    y=bottom-19
    points={}
    for name,offset,expected in (
        (action,47,'54cdb4b4cc2d792b9c78285238fa22b16ad0e013dd2abc9937a4790bb32cb389'),
        ('Cancel',137,'6d7060fe24912310760dd37e558f4dfe5d74e40e171fa8ebeb71f8dd9e271648')):
        x=left+offset
        rect=(x-35,y-9,x+35,y+10)
        # Keep the existing exact Apply and Cancel glyph checks. History
        # uses the same Motif action row with the operation as its label.
        if name in ('Undo','Redo'):
            if tools['words'](frame,rect).strip()!=name:
                raise ValueError(('unverified history operation',name,x,y))
            points[name]=(x,y)
            continue
        mask=frame.crop(rect).convert('L').point(lambda v:255 if not v else 0)
        box=mask.getbbox()
        if box is None or sha256(mask.crop(box).tobytes()).hexdigest()!=expected:
            raise ValueError(('unverified selector button',name,x,y))
        points[name]=(x,y)
    return points[response]


class Selectors(fmt['Formatting']):
    def choose(self,i,cmd,response,events):
        self.select(i)
        self.activate(i,cmd,response,events,fmt['bars'][self.app],*choices[cmd])

    def activate(self,i,cmd,response,events,bar,title,value):
        case=cmd+'-'+response+'-'+str(i)
        source=f'modules/s{self.app}/toolbar/{bar}.xml'
        control=self.evidence.resolve(source,'.uno:'+cmd,'native')
        button=self.evidence.resolve(f'native/s{self.app}/{bar}/{cmd}','',response)
        _,rows=self.scan(case+'-before')
        matches=[r for r in rows if r['source']==source and r['command']=='.uno:'+cmd]
        if len(matches)!=1 or len(matches[0]['centers'])!=1:
            observed='missing toolbar occurrence' if not matches else 'unresolved toolbar icon'
            self.shot(case+'-blocked')
            self.evidence.record(control,case,title,observed,case+'-before.png',
                                 case+'-blocked.png','blocked',artifacts=(case+'-before.json',))
            raise ValueError((observed,source,cmd))
        center,=matches[0]['centers']
        events.append((case,control,button,i,response,value))
        self.click(*center,trace=case)
        deadline=time.monotonic()+45
        frame=self.shot(case+'-first')
        while True:
            try:
                words=selector_title(frame)
            except ValueError as exc:
                words=str(exc)
            if words==title:
                frame.save(self.folder/(case+'-form.png'))
                break
            if time.monotonic()>deadline:
                raise ValueError(('selector title missing',title,words))
            time.sleep(.5)
            frame=self.shot(case+'-form')
        for char in value:
            name={' ':'spc','.':'dot'}.get(char,char.lower())
            self.send('sendkey '+('shift-' if char.isupper() else '')+name,.18)
        time.sleep(.6)
        entered=self.shot(case+'-entered')
        x,y=response_point(entered,response)
        if not (330<x<822 and 360<y<710):
            raise ValueError(('response outside selector',x,y))
        self.position(x,y)
        try:
            self.send('mouse_button 1',.25)
            self.shot(case+'-response')
        finally:
            self.send('mouse_button 0',1)
        self.editor(case+'-after')

    def run(self):
        launch=self.fixture_command()
        self.open_file('initial',launch('saved',initial=True))
        cases=plan(self.app)
        for i in range(len(cases)):
            if i:
                self.send('sendkey ret',.55)
            for digit in str(301+i):
                self.send('sendkey '+digit,.18)
        if self.app=='calc':
            self.send('sendkey ret',1)
        self.editor('numbered')
        events=[]
        verified=None
        try:
            for i,case in enumerate(cases):
                if case:
                    self.choose(i,*case,events)
            self.send('sendkey ctrl-home',1)
            self.editor('formatted')
            self.send('sendkey ctrl-s',12)
            saved=self.close_file('saved')
            self.open_file('reopen',launch('returned'))
            self.send('sendkey ctrl-home',1)
            self.editor('restored')
            returned=self.close_file('returned')
            if saved!=returned:
                raise ValueError('changed selector fixture after reopening')
            result=check(self.app,returned)
            (self.folder/'selectors.json').write_text(json.dumps(dict(
                app=self.app,sha256=sha256(saved).hexdigest(),rows=result,cases=cases))+'\n')
            verified=result
        finally:
            self.record_choices(events,verified)

    def record_choices(self,events,verified):
        for case,control,button,i,response,value in events:
            after=case+'-after.png'
            if not (self.folder/after).is_file():
                self.shot(case+'-after')
            files=[case+'-'+n+'.png' for n in ('form','pressed','entered','response')
                   if (self.folder/(case+'-'+n+'.png')).is_file()]
            outcome='blocked'
            actual='no verified saved effect'
            if verified is not None:
                ext=fmt['docs']['exts'][self.app]
                files.extend(['selectors.json','saved.'+ext,'returned.'+ext,'restored.png'])
                outcome='cancelled' if response=='Cancel' else 'effect'
                actual=json.dumps(verified[i])
            self.evidence.record(control,case,response+' '+value,actual,
                                 case+'-before.png',after,outcome,artifacts=files)
            if case+'-response.png' in files:
                self.evidence.record(button,case,response+' '+value,actual,
                                     case+'-entered.png',after,outcome,artifacts=files)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=('writer','calc'))
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Selectors(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.run()
