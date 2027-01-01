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
    'shadowcb':((744,526),(756,515,816,539),'051baa2761283980ce625f79b5ae7c91a30ab7624548587af3ed6852ec588e92'),
    'ok':((450,798),(415,789,493,810),'855f368552b032cabd7200efcd7b7f6e62f80d5340532d2fd143df7cf8db0cb9'),
}


def target(frame,name):
    point,rect,expected=buttons[name]
    bounds=tools['character_page_bounds'](frame)
    if not bounds or bounds[3]-bounds[1]<300:
        raise ValueError(('missing Character dialog',name))
    if name in ('reset','ok'):
        dx,dy=bounds[0]-318,bounds[3]-817
        x,y,r,b=rect
        if sha256(frame.crop((x+dx,y+dy,r+dx,b+dy)).tobytes()).hexdigest()!=expected:
            raise ValueError(('unverified Character action',name))
    else:
        dx,dy=tools['character_label'](frame,bounds,rect,expected)
    return point[0]+dx,point[1]+dy


def selection_preview(frame,number):
    # A selection replaces the blank dialog's sample text. Check the
    # selected digits between the baselines and the entire viewport.
    paper=tools['preview_paper'](frame)
    if not paper:
        return False
    x,y,end=paper
    center=(x+end)//2
    if any(frame.getpixel((i,y+67))!=(0,0,0) for i in (x+12,end-5)):
        return False
    return tools['words'](frame,(center-12,y+51,center+14,y+67)).strip()==str(number)


# Selected digits on the fixed 8-bit desktop in both 742 runs. Only
# compare ink in the digit cell, independent of dialog origin and width.
effect_masks={
    ('outlinecb',302):'b8c61d25f3e64eb2a85925ee8252e1eb6a2127199c00ea112ce27a9cbb75a57c',
    ('outlinecb',305):'dbb1cb85d8a721230ab079c057db7669b29e1c2f7c921ceaf1d6f65518a3130b',
    ('shadowcb',303):'e462928f8b86e24125c85010bd9c9d3bb69d2a49073031b062d0ef504d696e32',
    ('shadowcb',306):'2aa1f8342c2c758a89c258323dd58e8aed7b5d87941aac0515b09f0ca563f37c',
}


def styled_preview(frame,cmd,number):
    paper=tools['preview_paper'](frame)
    if not paper:
        return False
    x,y,end=paper
    center=(x+end)//2
    if any(frame.getpixel((i,y+67))!=(0,0,0) for i in (x+12,end-5)):
        return False
    digits=frame.crop((center-20,y+45,center+21,y+67)).convert('L')
    mask=bytes(v<230 for v in digits.tobytes())
    return sha256(mask).hexdigest()==effect_masks[cmd,number]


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

    def check_effect(self,before,cmd,number,label):
        x,y=target(before,cmd)
        box=(x-4,y-4,x+4,y+4)
        if before.crop(box).getcolors()!=[(64,(174,178,195))]:
            raise ValueError(('expected unchecked box',cmd))
        self.press(x,y)
        self.position(157,217)
        for sample in range(8):
            frame=self.shot(label)
            if not tools['character_cancel'](frame):
                raise ValueError((label,'dialog lost'))
            if not self.checked(frame,x,y):
                reason='missing check mark'
            elif not styled_preview(frame,cmd,number):
                reason='missing or incorrect '+cmd+' preview'
            else:
                return frame
            if not sample:
                frame.save(self.folder/(label+'-initial.png'))
            time.sleep(.5)
        raise ValueError((label,reason))

    def reset_effects(self,case,before,number):
        # Test the disabled control while no decoration is selected, then
        # deliberately dirty this page. Reset must leave the dialog open.
        prev=before
        hidden=target(before,'hiddencb')
        for x,y in (hidden,target(before,'individualwordscb')):
            if before.crop((x-4,y-4,x+4,y+4)).getcolors()!=[(64,(174,178,195))]:
                raise ValueError(('expected unchecked effect',x,y))
        source=case+'-before.png'
        for name in ('individualwordscb','hiddencb','reset'):
            entry=self.evidence.resolve(dialog if name=='reset' else page,'',name)
            label=case+'-'+name
            if name=='reset':
                # Hidden alone leaves the digits unchanged. Require a visible
                # transition both ways so stale pixels cannot pass Reset.
                prev=self.check_effect(prev,'outlinecb',number,case+'-dirty')
                source=case+'-dirty.png'
                if not self.checked(prev,*hidden):
                    raise ValueError((label,'Hidden cleared before Reset'))
                outline=target(prev,'outlinecb')
            x,y=target(prev,name)
            expected={'individualwordscb':'disabled','hiddencb':'checked','reset':'restored'}[name]
            self.press(x,y)
            self.position(157,217)
            observed='control state mismatch'
            for sample in range(8):
                frame=self.shot(label)
                if not tools['character_cancel'](frame):
                    observed='dialog lost'
                    break
                if name=='individualwordscb':
                    area=(x-11,y-12,x+139,y+11)
                    valid=frame.crop(area).tobytes()==before.crop(area).tobytes()
                elif name=='hiddencb':
                    valid=self.checked(frame,x,y)
                else:
                    errors=[]
                    for key,(hx,hy) in [('Hidden',hidden),('Outline',outline)]:
                        area=(hx-4,hy-4,hx+4,hy+4)
                        if frame.crop(area).tobytes()!=before.crop(area).tobytes():
                            errors.append(key+' still marked')
                    if not tools['disabled_captions'](frame):
                        errors.append('disabled captions changed')
                    if not tools['preview_paper'](frame):
                        errors.append('missing preview canvas')
                    elif not selection_preview(frame,number):
                        errors.append('plain digits not restored')
                    observed=', '.join(errors)
                    valid=not errors
                if valid:
                    observed=expected
                    break
                if not sample:
                    frame.save(self.folder/(label+'-initial.png'))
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
        self.font_effects(case+'-open','preview '+str(301+i),opened)
        before=self.shot(case+'-before')
        if self.reset and cmd=='outlinecb':
            before=self.reset_effects(case,before,301+i)
        entry=self.evidence.resolve(page,'',cmd)
        attempts[i]=entry,case
        checked=self.check_effect(before,cmd,301+i,case+'-checked')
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
