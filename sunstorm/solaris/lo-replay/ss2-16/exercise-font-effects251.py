# SPDX-License-Identifier: MPL-2.0
"""Verify Character / Font Effects checkboxes and OK on selected Writer text."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import time

fmt=runpy.run_path(str(Path(__file__).with_name('exercise-format251.py')))
tools=fmt['tools']
dialog='modules/swriter/ui/characterproperties.ui'
page='cui/ui/effectspage.ui'
# Enabled labels on the 8-bit SS2 Font Effects page. Exclude the checkbox,
# which changes state. The ODF exporter writes 1pt 1pt for CharShadowed.
buttons={
    'individualwordscb':((461,424),(470,412,600,435),'9355c2539ab4af851ca682c91d268fda5caa988561ead151583116aa19434bc1'),
    'hiddencb':((745,489),(751,477,810,502),'344ab041434c2c59be4d0cd48e01f683a76747c7e14c7d0f366d63e804dd517f'),
    'reset':((365,798),(329,786,399,807),'ad49f42f59326bdd6ec6c572ff4b31491a10f05c1ae5ed4b20c16c8a4c9e7255'),
    'outlinecb':((662,526),(673,515,732,539),'02bcac2645c1ac9d50d2dbe6fabbe3f57a53d38d795930304811255cde5aee8f'),
    'shadowcb':((744,526),(756,515,824,539),'d3223aec8d717a3cbd4f9439726e397daeec0e47cebb5e30ef6d99fe27cfada6'),
    'ok':((450,798),(415,789,493,810),'855f368552b032cabd7200efcd7b7f6e62f80d5340532d2fd143df7cf8db0cb9'),
}


def target(frame,name):
    point,rect,expected=buttons[name]
    if not tools['character_cancel'](frame) or sha256(frame.crop(rect).tobytes()).hexdigest()!=expected:
        raise ValueError(('unverified Character control',name))
    return point


def selection_preview(frame,number):
    # A selection replaces the blank dialog's sample text. Check the
    # selected digits between the baselines and the entire viewport.
    if not tools['character_cancel'](frame):
        return False
    if any(frame.getpixel((x,y))!=(255,255,255)
           for x in (344,580,816) for y in (644,735)):
        return False
    if any(frame.getpixel((x,698))!=(0,0,0) for x in (344,816)):
        return False
    return tools['words'](frame,(564,682,590,698)).strip()==str(number)


class FontEffects(fmt['Formatting']):
    reset=False
    extra_properties={'outlinecb':('style:text-outline','true'),'shadowcb':('fo:text-shadow','1pt 1pt'),
                      'hiddencb':('text:display','none')}

    def commands(self):
        return [None,'outlinecb','shadowcb',None,'outlinecb','shadowcb',None]

    def routing_evidence(self,case):
        return tuple(case+s+'.png' for s in ('-checked','-ok') if (self.folder/(case+s+'.png')).is_file())

    def press(self,x,y):
        self.position(x,y)
        try:
            self.send('mouse_button 1')
        finally:
            self.send('mouse_button 0',1)

    @staticmethod
    def checked(frame,x,y):
        # Require ink inside the indicator, not a focus or hover change.
        return sum(frame.getpixel((a,b))==(0,0,0)
                   for a in range(x-4,x+4) for b in range(y-4,y+4))>=12

    def reset_effects(self,case,before,number):
        # Test the disabled control while no decoration is selected, then
        # deliberately dirty this page. Reset must leave the dialog open.
        prev=before
        for x,y in ((745,489),(461,424)):
            if before.crop((x-4,y-4,x+4,y+4)).getcolors()!=[(64,(174,178,195))]:
                raise ValueError(('expected unchecked effect',x,y))
        source=case+'-before.png'
        for name in ('individualwordscb','hiddencb','reset'):
            entry=self.evidence.resolve(dialog if name=='reset' else page,'',name)
            label=case+'-'+name
            x,y=target(prev,name)
            expected={'individualwordscb':'disabled','hiddencb':'checked','reset':'restored'}[name]
            self.press(x,y)
            self.position(157,217)
            observed='control state mismatch'
            for _ in range(8):
                frame=self.shot(label)
                if not tools['character_cancel'](frame):
                    observed='dialog lost'
                    break
                if name=='individualwordscb':
                    area=(450,412,600,435)
                    valid=frame.crop(area).tobytes()==before.crop(area).tobytes()
                elif name=='hiddencb':
                    valid=self.checked(frame,x,y)
                else:
                    area=(741,485,749,493)
                    valid=(frame.crop(area).tobytes()==before.crop(area).tobytes()
                           and tools['disabled_captions'](frame) and selection_preview(frame,number))
                if valid:
                    observed=expected
                    break
                time.sleep(.5)
            outcome='failed' if observed!=expected else 'disabled' if name=='individualwordscb' else 'effect'
            self.evidence.record(entry,label,expected,observed,source,label+'.png',outcome)
            if observed!=expected:
                raise ValueError((label,observed))
            prev,source=frame,label+'.png'
        return prev

    def apply(self,i,cmd,attempts):
        self.select(i)
        case=cmd+'-'+str(301+i)
        def opened(before):
            for _ in range(15):
                frame=self.shot(case+'-before')
                if selection_preview(frame,301+i) and tools['disabled_captions'](frame):
                    return 'preview '+str(301+i)
                time.sleep(1)
            if selection_preview(frame,301+i):
                return 'incorrect disabled captions'
            return 'missing Font Effects preview'
        self.exercise('textobjectbar','.uno:Color',case+'-open','preview '+str(301+i),opened)
        before=self.shot(case+'-before')
        if self.reset and cmd=='outlinecb':
            before=self.reset_effects(case,before,301+i)
        entry=self.evidence.resolve(page,'',cmd)
        attempts[i]=entry,case
        x,y=target(before,cmd)
        box=(x-4,y-4,x+4,y+4)
        if before.crop(box).getcolors()!=[(64,(174,178,195))]:
            raise ValueError(('expected unchecked box',cmd))
        self.press(x,y)
        self.position(157,217)
        checked=self.shot(case+'-checked')
        if not self.checked(checked,x,y):
            raise ValueError(('missing check mark',cmd))
        self.press(*target(checked,'ok'))
        self.editor(case+'-ok')
        self.editor(case+'-after')

    def run(self):
        super().run()
        # Only after the entire archive check passes can OK be credited.
        ok=self.evidence.resolve(dialog,'','ok')
        for i,cmd in enumerate(self.commands()):
            if cmd:
                case=cmd+'-'+str(301+i)
                self.evidence.record(ok,case+'-accept',cmd,cmd,case+'-checked.png',
                                     case+'-ok.png','effect',artifacts=('format.json','saved.odt','returned.odt'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reset',action='store_true')
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=FontEffects(args.vm,'writer',args.output)
    desk.reset=args.reset
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.run()
