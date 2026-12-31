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
ns=fmt['ns']
key=fmt['key']
choices={'CharFontName':('Font Name','Liberation Mono'),
         'FontHeight':('Font Size','17.5'),
         'StyleApply':('Paragraph Style','Title')}


def plan(app):
    commands=list(choices) if app=='writer' else ['CharFontName','FontHeight']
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
    actual=[]
    for i,row in enumerate(props):
        font=row.get(key('style:font-name'))
        family=families.get(font,font)
        size=row.get(key('fo:font-size'))
        style=paragraphs[i].get(key('text:style-name')) if app=='writer' else None
        actual.append((family,size,style))
    base=actual[0]
    if base!=actual[-1] or any(v in base for v in ('Liberation Mono','17.5pt','Title')):
        raise ValueError(('unexpected guard formatting',base,actual[-1]))
    for i,case in enumerate(cases):
        if not case:
            continue
        cmd,response=case
        family,size,style=actual[i]
        if response=='Cancel':
            valid=actual[i]==base
        elif cmd=='CharFontName':
            valid=family=='Liberation Mono' and size==base[1]
        elif cmd=='FontHeight':
            valid=size=='17.5pt' and family==base[0]
        else:
            valid=style=='Title'
        if not valid:
            raise ValueError(('incorrect selector effect',i,case,actual[i],base))
    return actual


class Selectors(fmt['Formatting']):
    def choose(self,i,cmd,response,events):
        self.select(i)
        title,value=choices[cmd]
        case=cmd+'-'+response+'-'+str(i)
        bar=fmt['bars'][self.app]
        source=f'modules/s{self.app}/toolbar/{bar}.xml'
        control=self.evidence.resolve(source,'.uno:'+cmd,'native')
        button=self.evidence.resolve(f'native/s{self.app}/{bar}/{cmd}','',response)
        _,rows=self.scan(case+'-before')
        row,=[r for r in rows if r['source']==source and r['command']=='.uno:'+cmd]
        center,=row['centers']
        events.append((case,control,button,i,response,value))
        self.click(*center,trace=case)
        deadline=time.monotonic()+45
        while True:
            frame=self.shot(case+'-form')
            words=tools['words'](frame,(330,190,822,710))
            if title in ' '.join(words.split()):
                break
            if time.monotonic()>deadline:
                raise ValueError(('selector title missing',title,words))
            time.sleep(.5)
        for char in value:
            name={' ':'spc','.':'dot'}.get(char,char.lower())
            self.send('sendkey '+('shift-' if char.isupper() else '')+name,.18)
        time.sleep(.6)
        entered=self.shot(case+'-entered')
        x,y=tools['locate_word'](entered,response)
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
