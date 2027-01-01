# SPDX-License-Identifier: MPL-2.0
"""Exercise View controls twice, tying native check states to visible effects."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import time
from PIL import Image

here=Path(__file__).resolve().parent
navigation=runpy.run_path(str(here/'exercise-navigation251.py'))
top=runpy.run_path(str(here/'exercise-headings251.py'))
menus=runpy.run_path(str(here/'menu-observations251.py'))
parent='.uno:ViewMenu'
status='StatusBarVisible'
plans={'writer':(status,'ShowBoundaries','ShowWhitespace'),
       'calc':(status,'ToggleSheetGrid','ViewRowColumnHeaders','InputLineVisible'),
       'draw':(status,)}

# English native 8-bit captions, including their mnemonic underlines.
# Locate by ink relative to the posted pane, never by an ordinal alone.
labels={
    status:'4d1ea97acabe249ecbccbb7f66dd0991f6523b48c9e24e323cff2d6b0c4899eb',
    'ShowBoundaries':'f88e5551fb52b3aea6cc9168ef9a383bdc642f2611ec924787490adfc2a09e08',
    'ShowWhitespace':'9302eb0d921eefd88c3305969e912493f5726ccb65f131ebc7c434badeee29ec',
    'ToggleSheetGrid':'0e4847bddc55f48c5e749965195c0eec60bf0da12acf002071da79c894407b4d',
    'ViewRowColumnHeaders':'22618d3f75253bc877b63c5d4add4c7f09a43853d76c87012a1830f4992c297a',
    'InputLineVisible':'d00c4cce6f4ab6db80837ad087a75e47d210eba143f52ec5d5434f73e302e77e'}
checked='9add497fd06d17d9b905656ad489bb139fd448496cbffe83ad25dbc34093f08e'
base=(174,178,195)
active=(147,151,165)
white=(255,255,255)


def controls(entries,app):
    source=f'modules/s{app}/menubar/menubar.xml'
    result={}
    for cmd in plans[app]:
        matches=[r for r in entries if r['app']==app and r['area']=='menubar'
                 and r['control'].rsplit('#',1)[0]==source and r['kind']=='item'
                 and r['parents']==[parent] and r['command']=='.uno:'+cmd]
        if len(matches)!=1:
            raise ValueError(('ambiguous or missing View control',app,cmd))
        result[cmd]=matches[0]
    return result


def locate(frame,span,cmd,on):
    left=top['pane'](frame,span)
    bottom=53
    while bottom<frame.height and frame.getpixel((left,bottom))==(220,222,229):
        bottom+=1
    if bottom>=frame.height or frame.getpixel((left+195,50))!=(220,222,229):
        raise ValueError('incomplete View pane')
    ink=frame.crop((left+18,0,left+169,bottom)).convert('L').point(lambda v:255 if v==0 else 0)
    hits=[y for y in range(60,bottom-9)
          if sha256(ink.crop((0,y-9,151,y+9)).tobytes()).hexdigest()==labels[cmd]]
    if len(hits)!=1:
        raise ValueError(('ambiguous or missing View label',cmd,hits))
    y=hits[0]
    marker=frame.crop((left+6,y-5,left+15,y+5))
    if on:
        if sha256(marker.tobytes()).hexdigest()!=checked:
            raise ValueError(('expected checked View entry',cmd))
    elif marker.getcolors()!=[(90,base)]:
        raise ValueError(('expected clear View entry',cmd))
    return left+190,y


def verify_armed(frame,point,cmd):
    x,y=point
    # The pointer is in the space to the right of the caption.
    ink=frame.crop((x-172,y-9,x-21,y+9)).convert('L').point(lambda v:255 if v==0 else 0)
    if (sha256(ink.tobytes()).hexdigest()!=labels[cmd] or
            any(frame.getpixel((x-15,j))!=active for j in range(y-2,y+3))):
        raise ValueError(('View row not armed',cmd))


def areas(app,cmd):
    if cmd==status:
        x=40 if app=='draw' else 13
        return [(x,875,x+17,893),(995,881,1099,888)]
    return {'ShowBoundaries':[(877,205,896,223)],
            'ShowWhitespace':[(380,136,500,151),(877,205,896,223)],
            'ToggleSheetGrid':[(580,405,1040,700)],
            'ViewRowColumnHeaders':[(10,175,34,435),(400,137,730,149)],
            'InputLineVisible':[(10,107,61,131),(580,136,940,150)]}[cmd]


def verify_surface(app,cmd,frame,on):
    top['headings'](app,frame)
    patches=[frame.crop(r) for r in areas(app,cmd)]
    def count(image,color):
        return sum(n for n,c in image.getcolors(image.width*image.height) if c==color)
    a=patches[0]
    size=a.width*a.height
    if cmd==status:
        icon=('8af5a5475c185de2b5d72a0c8e0ae5fe75e14c1be3c2849faff5859a3b3b9a0c' if app=='draw'
              else '9aadbe19bdd4ae684dffbcbf9289823fd74ebf46c0ae59791c89398e17e9d9bb')
        slider=count(patches[1].crop((0,3,104,4)),(0,0,0))
        ok=(sha256(a.tobytes()).hexdigest()==icon)==on and (slider>=80 if on else slider<8)
    elif cmd=='ShowBoundaries':
        ok=count(a,white)==size-38 if on else count(a,white)==size
    elif cmd=='ShowWhitespace':
        ok=(count(a,base)==1560 if on else count(a,white)==size)
    elif cmd=='ToggleSheetGrid':
        grid=count(a,(204,204,204))
        ok=grid>8000 and grid+count(a,white)==size if on else count(a,white)==size
    elif cmd=='ViewRowColumnHeaders':
        ok=all(count(p,base)>p.width*p.height*.6 and count(p,(0,0,0))>=10
               for p in patches) if on else all(count(p,white)>p.width*p.height*.8 for p in patches)
    elif cmd=='InputLineVisible':
        ok=(count(a,(51,153,204))==42 and count(patches[1],base)>3000 if on
            else count(a,(51,153,204))==0 and count(patches[1],white)>3500)
    else:
        raise ValueError(cmd)
    if not ok:
        raise ValueError(('wrong rendered View state',app,cmd,on))
    return [p.tobytes() for p in patches]


def transitions(entries,app,trace):
    wanted=controls(entries,app)
    tokens={menus['token']('.uno:'+cmd):cmd for cmd in wanted}
    panes={}
    for row in menus['reconcile'](entries,app,trace.decode('ascii').splitlines()):
        if row['area']!='menubar' or row['path']!=[menus['token'](parent)]:
            continue
        rows=panes.setdefault(row['pane'],{})
        cmd=tokens.get(row['token'])
        if not cmd:
            continue
        if (cmd in rows or not row['enabled'] or row['state']!='offered' or
                row['kind']!='item' or row['candidates']!=[wanted[cmd]['control']]):
            raise ValueError(('invalid View binding',cmd,row))
        rows[cmd]=row['checked']
    expected=[dict.fromkeys(wanted,True)]
    for cmd in wanted:
        expected.extend([{**expected[0],cmd:False},expected[0]])
    states=[]
    for rows in panes.values():
        if not states or rows!=states[-1]:
            states.append(rows)
    if states!=expected:
        raise ValueError(('View check transitions',states,expected))
    return wanted


def audit(folder,app,entries):
    wanted=transitions(entries,app,(folder/'menus.trace').read_bytes())
    for cmd in wanted:
        sequence=[]
        for phase in ('before','hidden','restored'):
            name=cmd+'-'+phase
            with Image.open(folder/(name+'.png')) as frame:
                sequence.append(verify_surface(app,cmd,frame,phase!='hidden'))
                span=top['headings'](app,frame)[2]
            with Image.open(folder/(name+'-posted.png')) as menu:
                point=locate(menu,span,cmd,phase!='hidden')
            if phase!='restored':
                with Image.open(folder/(name+'-armed.png')) as armed:
                    verify_armed(armed,point,cmd)
        if sequence[0]!=sequence[2] or any(a==b for a,b in zip(*sequence[:2])):
            raise ValueError(('View change or restoration missing',cmd))
    return wanted


def artifacts(cmd):
    return (['menus.trace',cmd+'-restored.png']+
            [cmd+'-'+phase+'-posted.png' for phase in ('before','hidden','restored')]+
            [cmd+'-'+phase+'-armed.png' for phase in ('before','hidden')])


class Views(top['Headings']):
    def observe(self,name,fn):
        deadline=time.monotonic()+15
        while True:
            try:
                return fn(self.shot(name))
            except ValueError:
                if time.monotonic()>=deadline:
                    raise
                time.sleep(.3)

    def edit(self):
        self.position(157,217)
        for cmd,entry in controls(self.evidence.entries,self.app).items():
            for phase in ('before','hidden','restored'):
                name=cmd+'-'+phase
                on=phase!='hidden'
                self.observe(name,lambda f:verify_surface(self.app,cmd,f,on))
                before=self.editor(name)
                verify_surface(self.app,cmd,before,on)
                span=top['headings'](self.app,before)[2]
                x=sum(span)//2
                if phase=='before':
                    self.attempts[cmd]=(entry,'blocked')
                self.click(x,41,trace=name)
                tx,ty=self.observe(name+'-posted',lambda f:locate(f,span,cmd,on))
                if phase=='restored':
                    self.send('sendkey esc',1)
                else:
                    # Stay inside View even if a cascade opens on the way.
                    dx,dy=tx-x,ty-41
                    while dx or dy:
                        a,b=min(dx,55),min(dy,55)
                        self.send(f'mouse_move {a} {b}')
                        dx-=a
                        dy-=b
                    self.observe(name+'-armed',lambda f:verify_armed(f,(tx,ty),cmd))
                    self.attempts[cmd]=(entry,'failed')
                    try:
                        self.send('mouse_button 1')
                    finally:
                        self.send('mouse_button 0',1)
                self.position(157,217)
                def dismissed(f):
                    top['headings'](self.app,f)
                    rect=(96,55,207,99)
                    if before.crop(rect).tobytes()!=f.crop(rect).tobytes():
                        raise ValueError(('View still covers toolbar',cmd))
                self.observe(name+'-dismissed',dismissed)
            # A visually completed action still needs trace and ODF evidence.
            self.attempts[cmd]=(entry,'blocked')
        expected=top['docs']['Documents'].edit(self)
        if self.app=='calc':
            navigation['add_sheet'](self)
        return expected

    @staticmethod
    def verify_saved(app,data):
        if app=='calc':
            return navigation['workbook'](data)
        return top['docs']['verify'](app,data)

    def run_document(self):
        try:
            self.check_views()
        except Exception as error:
            navigation['record_failures'](self,error)
            raise

    def check_views(self):
        self.attempts={}
        expected='View control hidden and restored with native state'
        try:
            top['docs']['Documents'].run_document(self)
            trace=menus['trace_block'](self.capture,self.nonce)
            (self.folder/'menus.trace').write_bytes(trace)
            verified=audit(self.folder,self.app,self.evidence.entries)
        except Exception as error:
            for cmd,(entry,outcome) in self.attempts.items():
                frames=[p.name for p in self.folder.glob(cmd+'-*.png')
                        if p.name!=cmd+'-before.png']
                if not frames:
                    continue
                last=max(frames,key=lambda name:(self.folder/name).stat().st_mtime_ns)
                self.evidence.record(entry,'view-'+cmd,expected,repr(error),
                                     cmd+'-before.png',last,outcome,
                                     artifacts=sorted(set(frames)-{last}))
            raise
        for cmd,entry in verified.items():
            self.evidence.record(entry,'view-'+cmd,expected,expected,cmd+'-before.png',
                                 cmd+'-hidden.png','effect',artifacts=artifacts(cmd))
        for row,outcome,expected,before,after,proof in navigation['results'](
                self.folder,self.app,self.evidence.entries):
            self.evidence.record(row,'strip-'+row['detail'],expected,expected,before,after,
                                 outcome,artifacts=proof)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=plans)
    for key in ('output','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    desk=Views(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=top['docs']['tools']['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.icons=args.icons
        desk.run_document()
