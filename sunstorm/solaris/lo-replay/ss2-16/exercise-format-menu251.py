# SPDX-License-Identifier: MPL-2.0
"""Drive nested Motif menus on the fixed SS2 8-bit CDE test desktop.

Record only the leaf reached through both posted menus. Verify
the saved styles with the toolbar fixture and its untouched guard rows.
"""
import argparse
import json
import os
import re
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import runpy
import time
from PIL import Image

fmt=runpy.run_path(str(Path(__file__).with_name('exercise-format251.py')))
tools=fmt['tools']
alias={'Underline':'UnderlineSingle'}
# English CDE captions on the fixed SS2 desktop, including mnemonic
# underlines in the parent and leaf masks below. Do not use accelerators
# such as Ctrl+B that bypass the menu.
parent_keys={'FormatTextMenu':'x','NumberFormatMenu':'n'}
leaf_keys={'Bold':'b','Italic':'i','Underline':'g','Strikeout':'o',
           'SuperScript':'p','SubScript':'r','WrapText':'x',
           'NumberFormatPercent':'p','NumberFormatCurrency':'c','NumberFormatDate':'d'}
groups={
    'writer':{'FormatTextMenu':('Bold','Italic','Underline','Strikeout','SuperScript','SubScript')},
    'calc':{'FormatTextMenu':('Bold','Italic','Underline','WrapText'),
            'NumberFormatMenu':('NumberFormatPercent','NumberFormatCurrency','NumberFormatDate')},
}


extra={'UnderlineDouble':('style:text-underline-type','double'),
       'Overline':('style:text-overline-style','solid'),
       'Shadowed':('fo:text-shadow','1pt 1pt'),
       'OutlineFont':('style:text-outline','true')}
extended={app:dict(routes,FormatTextMenu=routes['FormatTextMenu']+tuple(extra)+
                   (('Strikeout',) if app=='calc' else ())) for app,routes in groups.items()}


extended['calc']['NumberFormatMenu']+=('NumberFormatDecimal','NumberFormatTime',
    'NumberFormatScientific','NumberFormatThousands','NumberFormatStandard')


def plan(app,include_effects=False):
    routes=extended if include_effects else groups
    sequence=[cmd for group in routes[app].values() for cmd in group]
    return [None,*sequence,None,*sequence,None]


def caption(frame,x,y,width):
    if frame.size!=(1152,900):
        raise ValueError('wrong SS2 geometry')
    ink=frame.crop((x,y-9,x+width,y+9)).convert('L').point(lambda p:255 if p==0 else 0)
    return sha256(ink.tobytes()).hexdigest()


def parent_point(app,parent,frame):
    y,digest={
        'FormatTextMenu':(64,'764b633d556e983bb37c2c84447dd07cad8da348af297dc81a14b9834cfb2eb1'),
        'NumberFormatMenu':(106,'e1525db6f2cd4592c804e83600082e4166cb8d5b4b9e26630a4ada5a7655f81b'),
    }[parent]
    if parent not in groups[app] or caption(frame,210,y,130)!=digest:
        raise ValueError(('wrong Format submenu',app,parent))
    return 284,y


# Hash only black caption pixels. Disabled shadows, accelerators and
# neighbouring commands must not be mistaken for an enabled target.
leaves={
    'UnderlineDouble':(139,'46a10a421d0da9b7fc7f3fd279356c667ec51d278255c021a47d293b91589761'),
    'Overline':(185,'e89e252bb39f3040eefbc58d71361e55cc24926fcee1a899af7cb9ca76cf6127'),
    'Shadowed':(257,'add0675722b48408ceb6c3b22cb1729fad6e0ac3d96b565d056093b3694fd7f3'),
    'OutlineFont':(280,'151f869d7569e6ee8d187a33bf8368df0b5fb2d2d36db7b48278704f87c870d2'),
    'Bold':(70,'534695996a24876d99cb8840a858b9b6a747d9836b6f08f8b5035ed842be1caf'),
    'Italic':(93,'2b8341073a0ec61185504ffff5b9ae705ab9ae71303696682de2042931ce412a'),
    'Underline':(116,'42d99883895d494e18a87a47ca7d374f4f5a5fb64ffbf8e84efa1e3bd23a1d2d'),
    'Strikeout':(162,'cf80d25326f4cbef39516e92f33b26e1b5f5eb8c6ba1c6adc71e6b0b9ee90ab7'),
    'SuperScript':(211,'7187f00ed106da594a060d775b315e1a9efb3fec713b7afe0ce7baf967fc74e8'),
    'SubScript':(234,'bb4b7ba904520b14308ea175cb0ec2fe60129cf8a96f4445ef3fae0bbd51e3ee'),
    'WrapText':(302,'67323537cfbbaf52bbbbbfe2b5315280193f65e90d63e9918997a77e15c1314a'),
    'NumberFormatStandard':(112,'897bcc18501bae5141d0172ff56b4cae4d4f1889c2d66f72188ae4dddc433df4'),
    'NumberFormatDecimal':(135,'87eb0616686970a62210c146c682fb3454f5e0b93b9d45cb79b87577390823dd'),
    'NumberFormatTime':(227,'6b69ef99033176ad5cf074c903c4e4e6dc792368ffb93acc4abe375505d6b402'),
    'NumberFormatScientific':(250,'701aa5462fafbf107e51a1601d56654c9a6e0512643d7a3b5d88eae7ff6f1f87'),
    'NumberFormatThousands':(275,'6a7104289ff8d1d8a9e1ac1bc0b263732313f6092cea0fb1f4e8a9357820ae80'),
    'NumberFormatPercent':(158,'899f943d5cfe594366b69921d25fab0f5f5f36254075476b3ed5c60a95992bbb'),
    'NumberFormatCurrency':(181,'bf633f968969fbad4b9f060e0ffc066d0c2341e4aeb11c14f8fc52d4787d7e77'),
    'NumberFormatDate':(204,'0f1aa427cca40d654fae3289b3b7cc8680ea6e166cd1e8713f81a5189a291a74'),
}


def leaf_point(app,parent,cmd,frame):
    if cmd not in extended[app][parent]:
        raise ValueError(('unexpected menu route',app,parent,cmd))
    y,digest=leaves[cmd]
    if cmd in ('Shadowed','OutlineFont'):
        y+=2 if app=='writer' else -2
    x={'calc':468,'writer':500}[app]
    row=frame.crop((x,y-9,x+158,y+9)).convert('L').point(lambda p:255 if p==0 else 0)
    box=row.getbbox()
    if not box or sha256(row.crop(box).tobytes()).hexdigest()!=digest:
        raise ValueError(('unverified submenu label',app,cmd))
    return x+115,y


def number_ink(frame,i):
    # The first row starts at y=149 on the fixed 8-bit Calc desktop.
    # Exclude the grid, border of the selection and fill handle.
    y=151+16*i
    if not 0<i<40 or frame.size!=(1152,900):
        raise ValueError('unexpected Calc number format fixture')
    return frame.crop((40,y,116,y+14)).convert('RGB').tobytes()


def verify_numbers(folder,attempts,commands):
    for i,(_,case) in attempts.items():
        if not commands[i].startswith('NumberFormat'):
            continue
        def ink(name):
            with Image.open(folder/(name+'.png')) as image:
                return number_ink(image,i)
        changed=ink(case+'-after')
        if commands[i]=='NumberFormatStandard' and changed!=ink(case+'-general'):
            raise ValueError(('General did not restore original digits',case))
        if (changed==ink(case+'-before') or changed!=ink('formatted')
                or changed!=ink('restored')):
            raise ValueError(('inconsistent formatted cell before save or after reopen',case))


class MenuFormatting(fmt['Formatting']):
    gesture='click'
    include_effects=False
    extra_properties=dict(extra,Strikeout=('style:text-line-through-style','solid'),
        NumberFormatTime=('number:time-style','time'),
        NumberFormatDecimal=('number:number-style','decimal'),
        NumberFormatScientific=('number:number-style','scientific'),
        NumberFormatThousands=('number:number-style','grouped'),
        NumberFormatStandard=('number:number-style','general'))

    def probe_enabled(self):
        return self.gesture=='mnemonic' and os.environ.get('SST251_SESSION_INPUT')==str(self.vm)

    def fixture_command(self):
        launch=super().fixture_command()
        def command(name,initial=False):
            text=launch(name,initial=initial)
            if not initial or not self.probe_enabled():
                return text
            if self.private_fixture():
                if not text.startswith('/bin/ksh /mnt/session251.sh new '):
                    raise ValueError('review private mnemonic launcher')
                return text.replace(' new ',' menu ',1)
            old='/bin/ksh /mnt/office-run.sh reopen $p'
            if text.count(old)!=1:
                raise ValueError('review mnemonic test launcher')
            return text.replace(old,'SST251_MENU_FD=4 '+old+' 4>/dev/cua/a')
        return command

    @contextmanager
    def menu_probe(self,case):
        if not self.probe_enabled():
            yield
            return
        # Only keep fixed stage codes. Never archive shell or login text.
        names=dict(R='ready',K='key-routed',H='host-found',S='heading-selected',
                   F='populate',M='map',D='selection-returned',U='unmap',A='activate',
                   P='key-press',L='key-release',B='button-press',E='button-release',
                   C='crossing',O='focus-out',N='no-event',X='other-event',T='retire-panel',
                   I='opening-release',J='modifier-release')
        def stages(offset):
            with (self.vm/'serial.log').open('rb') as stream:
                stream.seek(offset)
                data=stream.read()
                return stream.tell(),[names[m.decode()] for m in
                    re.findall(rb'(?m)^@([RKHSFMDUAPLBECONXTIJ])\r?$',data)]
        start,prior=stages(self.offset)
        if 'ready' not in prior:
            raise RuntimeError('guest menu probe not ready')
        try:
            yield
        finally:
            end,events=stages(start)
            with (self.folder/'menu-stages.jsonl').open('a') as stream:
                print(json.dumps(dict(case=case,start=start,end=end,stages=events)),file=stream)

    def commands(self):
        return plan(self.app,self.include_effects)

    def verify_rendering(self,attempts,commands):
        if self.app=='calc':
            verify_numbers(self.folder,attempts,commands)

    def routing_evidence(self,case):
        return tuple(case+suffix+'.png' for suffix in
                     ('-general','-target','-pressed','-parent-first','-parent','-cascade-first','-cascade','-armed','-initial')
                     if (self.folder/(case+suffix+'.png')).is_file())

    def wait_for_pane(self,name,locate):
        # Opening a pane can require command-state updates in the editor.
        # Observe one gesture. Never replay the key, click or pointer move.
        start=time.monotonic()
        first=True
        while True:
            frame=self.shot(name)
            if first:
                frame.save(self.folder/(name+'-first.png'))
                first=False
            try:
                point=locate(frame)
            except ValueError:
                if time.monotonic()-start>=12:
                    print(name,'pane timeout',time.monotonic()-start,flush=True)
                    raise
                time.sleep(.25)
            else:
                print(name,'pane observed',time.monotonic()-start,flush=True)
                return point

    def move(self,x,y):
        while x or y:
            dx,dy=(max(-55,min(55,v)) for v in (x,y))
            self.send(f'mouse_move {dx} {dy}')
            x-=dx
            y-=dy

    def apply(self,i,cmd,attempts):
        self.select(i)
        case=('menu' if self.gesture=='click' else self.gesture)+'-'+cmd+'-'+str(301+i)
        parent,=[p for p,commands in extended[self.app].items() if cmd in commands]
        source='modules/s'+self.app+'/menubar/menubar.xml'
        entry=self.evidence.resolve(source,'.uno:'+alias.get(cmd,cmd))
        if entry['parents']!=['.uno:FormatMenu','.uno:'+parent] or entry['kind']!='item':
            raise ValueError(('wrong Format route',entry))
        self.position(157,217)
        if cmd=='NumberFormatStandard':
            # Setup only. General itself must be chosen through the menu.
            original=number_ink(self.editor(case+'-general'),i)
            self.send('sendkey ctrl-shift-5',1)
        before=self.editor(case+'-before')
        if cmd=='NumberFormatStandard' and number_ink(before,i)==original:
            raise ValueError('General setup did not change the cell')
        attempts[i]=entry,case
        if tools['words'](before,(5,29,700,52)).split()[:5]!=['File','Edit','View','Insert','Format']:
            raise ValueError('unexpected menu headings')
        if self.gesture=='mnemonic':
            with self.menu_probe(case), self.input_trace('menu'):
                self.send('sendkey alt-o',.25)
                self.wait_for_pane(case+'-parent',lambda frame:parent_point(self.app,parent,frame))
                self.send('sendkey '+parent_keys[parent],.25)
                self.wait_for_pane(case+'-cascade',lambda frame:leaf_point(self.app,parent,cmd,frame))
                self.send('sendkey '+leaf_keys[cmd],1)
        elif self.gesture=='drag':
            self.position(229,41)
            self.editor(case+'-target')
            try:
                self.send('mouse_button 1')
                self.shot(case+'-pressed')
                self.navigate(case,parent,cmd)
            finally:
                self.send('mouse_button 0',1)
        else:
            self.click(229,41,trace=case)
            self.navigate(case,parent,cmd)
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',1)
        if self.app=='calc' and cmd.startswith('NumberFormat'):
            # A posted menu can disappear before the new number appears.
            # Wait without moving the selection. Keep the first sample.
            original=number_ink(before,i)
            first=self.editor(case+'-initial')
            deadline=time.monotonic()+12
            while True:
                final=self.editor(case+'-after')
                current=number_ink(final,i)
                if current!=original and current==number_ink(first,i):
                    break
                if time.monotonic()>=deadline:
                    raise ValueError(('number format did not repaint',case))
                first=final
                time.sleep(.3)
        else:
            self.editor(case+'-after')

    def navigate(self,case,parent,cmd):
        x,y=self.wait_for_pane(case+'-parent',lambda frame:parent_point(self.app,parent,frame))
        self.move(x-229,y-41)
        # Never click to rescue a failed hover or press-drag gesture.
        if self.gesture=='click':
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',2)
        tx,ty=self.wait_for_pane(case+'-cascade',lambda frame:leaf_point(self.app,parent,cmd,frame))
        self.move(tx-x,0)
        self.move(0,ty-y)
        self.shot(case+'-armed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=groups)
    parser.add_argument('--gesture',choices=('click','drag','hover','mnemonic'),default='click')
    parser.add_argument('--effects',action='store_true')
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    if args.effects and args.gesture=='mnemonic':
        parser.error('Outline Font Effect has no mnemonic on this desktop')
    desk=MenuFormatting(args.vm,args.app,args.output)
    desk.include_effects=args.effects
    desk.gesture=args.gesture
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.run()
