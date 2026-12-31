# SPDX-License-Identifier: MPL-2.0
"""Activate querysavedialog buttons on disposable, named ODF documents."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import time

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
tools=docs['tools']
source='sfx/ui/querysavedialog.ui'
# Black strokes on the 8-bit CDE buttons. All three must match in order.
labels={
    'discard':'6dcc347c02221832ed524e3c04385ffffa6c743b9ad4ce50c080aad81b9d6b08',
    'cancel':'9d578a7f035a81b577e00e0c549c7cae86c8b61209f74a4473ee06d630a1a87a',
    'save':'459afdffacd6b57d22f8dd50288f768c0a311f709531edccbc42145cb504d259',
}
title='7604f4609bafe7bf34ccc43258015e6aca9e6951b5387393321ff9fa38ffa0b5'


def locate(frame):
    if frame.size!=(1152,900):
        raise ValueError('wrong desktop size')
    active=(178,77,122)
    xs=[x for x in range(frame.width) if frame.getpixel((x,450))==active]
    if not xs or xs[0]<10 or xs[-1]-xs[0]<370:
        raise ValueError('missing active prompt')
    left=xs[0]
    ys=[y for y in range(frame.height) if frame.getpixel((left,y))==active]
    top,bottom=ys[0],ys[-1]
    def ink(box,value):
        mask=frame.crop(box).convert('L').point(lambda x:255 if x==value else 0)
        return sha256(mask.tobytes()).hexdigest()
    mid=(left+xs[-1])//2
    if not any(ink((mid-79+i,top+5,mid+79+i,top+21),255)==title for i in (0,-1,1)):
        raise ValueError('wrong prompt title')
    targets={}
    for i,(name,digest) in enumerate(labels.items()):
        x=left+26+117*i
        if ink((x,bottom-42,x+96,bottom-22),0)!=digest:
            raise ValueError(('missing or disabled response',name))
        # Inside the bevel and to the right of the caption.
        targets[name]=(x+97,bottom-32)
    return targets


def writer_content(frame):
    # A two-pixel caret touching the final zero is read as a digit by
    # OCR. Accept only its exact on/off states in this fixed fixture.
    text=frame.crop((252,219,490,301)).convert('RGB')
    caret=(42,18,44,35)
    if text.crop(caret).getcolors() not in ([(34,(0,0,0))],[(34,(255,255,255))]):
        raise ValueError('unexpected marks after last digit')
    text.paste((255,255,255),caret)
    if tools['words'](text,(0,0,text.width,text.height)).replace(' ','').split()!=['12345','67890']:
        raise ValueError('lost edited paragraphs')
    return 'two paragraphs'


class Query(docs['Documents']):

    def show_content(self,frame):
        if self.app=='writer':
            return writer_content(frame)
        return super().show_content(frame)

    def verify_return(self,name,data):
        if name=='discard':
            if data!=self.blank:
                raise ValueError('discard changed the original archive')
        elif docs['verify'](self.app,data)!=self.expected:
            raise ValueError('saved content mismatch')

    def respond(self,name,case):
        self.position(157,217)
        self.editor(case+'-edited')
        self.send('sendkey alt-f4',1)
        entry=self.evidence.resolve(source,'',name)
        outcome='blocked'
        expected={'cancel':'edited document retained','discard':'original bytes retained',
                  'save':'edited content saved and reopened'}[name]
        observed='no verified response'
        artifacts=[]
        try:
            deadline=time.monotonic()+35
            while True:
                frame=self.shot(case+'-prompt')
                try:
                    x,y=locate(frame)[name]
                    break
                except ValueError:
                    if time.monotonic()>deadline:
                        raise
                    time.sleep(.5)
            self.position(x,y)
            target=self.shot(case+'-target')
            artifacts.append(case+'-target.png')
            rect=(x-6,y-6,x+7,y+7)
            if (target.crop(rect).tobytes()==frame.crop(rect).tobytes() or
                    locate(target)[name]!=(x,y)):
                raise ValueError('unverified pointer or changed prompt')
            outcome='failed'
            try:
                self.send('mouse_button 1')
                self.shot(case+'-pressed')
                artifacts.append(case+'-pressed.png')
            finally:
                self.send('mouse_button 0',2)
            self.position(157,217)
            if name=='cancel':
                self.editor(case+'-returned')
                if self.show_content(self.editor(case+'-retained'))!=self.expected:
                    raise ValueError('changes lost on cancel')
                outcome='cancelled'
            else:
                data=self.wait_return(name,timeout=120)
                artifacts.append(name+'.'+docs['exts'][self.app])
                self.verify_return(name,data)
                if name=='save':
                    frame=self.open_file('reopen',self.launch('returned'))
                    self.wait_content(frame,self.expected)
                    if self.close_file('returned')!=data:
                        raise ValueError('reopened archive changed')
                    artifacts.append('returned.'+docs['exts'][self.app])
                outcome='effect'
            observed=expected
        except Exception as exc:
            observed=str(exc) or type(exc).__name__
            raise
        finally:
            self.shot(case+'-after')
            self.evidence.record(entry,case,expected,observed,case+'-prompt.png',
                                 case+'-after.png',outcome,artifacts=artifacts)

    def run(self,action):
        self.launch=self.fixture_command()
        self.open_file('initial',self.launch(action,initial=True))
        self.expected=self.edit()
        for i in (1,2):
            self.respond('cancel','cancel'+str(i))
        self.respond(action,action)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=docs['exts'])
    parser.add_argument('action',choices=('save','discard'))
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Query(args.vm,args.app,args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        package=args.receipt.parent/'package'
        blank='blank.'+docs['exts'][args.app]
        desk.blank=(package/'tree'/blank).read_bytes()
        if (sha256(desk.blank).hexdigest()+'  '+blank) not in (package/'SHA256SUMS').read_text().splitlines():
            raise ValueError('blank fixture differs from installation receipt')
        desk.run(args.action)
