# SPDX-License-Identifier: MPL-2.0
"""Verify launch, minimize and restore on an empty disposable CDE workspace.

Install with install-ufs251.py --panel before logging in.
Requires the test Front Panel, no other editor, 1:1 pointer movement
and a clear desktop. Leave the unsaved edit open for further checks.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
from PIL import ImageChops

here=Path(__file__).resolve().parent
cde=runpy.run_path(str(here/'exercise-cde251.py'))
docs=runpy.run_path(str(here/'exercise-documents251.py'))
tools=docs['tools']
words=docs['words']
maximized=cde['driver']['maximized']


def panel(frame,package):
    if frame.size!=(1152,900) or maximized(frame):
        raise ValueError('expected an unobscured CDE desktop')
    start=807
    x,y=cde['icon'](frame.crop((0,start,1152,900)),package/'cde251/LoSuite.m.pm')
    return x,y+start


def drawer(frame,package):
    # All three entries must be visible exactly once and form a column
    # above the suite button. A File Manager folder is not a subpanel.
    x,y=panel(frame,package)
    centers=cde['folder'](frame,package)
    ys=[centers[app][1] for app in cde['apps']]
    if (len({v[0] for v in centers.values()})!=1 or
            any(abs(v[0]-x)>160 for v in centers.values()) or
            any(b-a<32 for a,b in zip(ys,ys[1:])) or not y-400<ys[0]<ys[-1]<807):
        raise ValueError('expected Writer, Calc and Draw in the LibreOffice drawer')
    return centers


def desktop_icon(frame,package,app):
    # dtwm places the first minimized window in the left column on the
    # empty test workspace. Never accept a drawer entry as a desktop icon.
    return cde['icon'](frame.crop((0,0,128,807)),package/'cde251'/('Lo'+app.title()+'.m.pm'))


class Desktop(docs['Documents']):
    wait_for=cde['Actions'].wait_for

    def workspace_three(self,package):
        # The SS2 login workspace holds the setup terminal. Switch only
        # from that terminal, using the actual CDE workspace button.
        self.position(157,217)
        before=self.shot('login-workspace')
        panel(before,package)
        caption=(441,862,494,885)
        if not docs['terminal'](before) or words(before,caption).strip()!='Three':
            raise ValueError('expected the test terminal and workspace Three')
        def active(frame):
            return all(frame.getpixel((x,860))==(178,77,122) for x in (436,452,478,550))
        if active(before):
            raise ValueError('already on workspace Three')
        self.activate(before,(492,874),'workspace',1)
        def clear(frame):
            return (active(frame) and words(frame,caption).strip()=='Three'
                    and not docs['terminal'](frame)
                    # Exact CDE backdrop and parked pointer from 725.
                    and sha256(frame.crop((0,0,1152,807)).tobytes()).hexdigest()
                    =='1ddff676d24ae8d141159314970b0098a3f4dafb5c3ebdf547062a95ef2ad7cc')
        self.wait_for('empty-workspace',clear,30)

    def activate(self,frame,center,name,count):
        x,y=center
        area=x-8,y-8,x+8,y+8
        # dtwm can recenter the pointer during workspace initialization.
        # Repeat only the motion, never the activation. Require the same
        # target pixels before repositioning and a changed pointer crop.
        for attempt in range(3):
            self.position(x,y)
            target=self.shot(name+'-pointer'+('' if not attempt else str(attempt)))
            if ImageChops.difference(frame.crop(area),target.crop(area)).getbbox():
                break
        else:
            raise ValueError('pointer missed '+name)
        for _ in range(count):
            try:
                self.send('mouse_button 1',.04)
            finally:
                self.send('mouse_button 0',.055)
        self.position(157,217)

    def ready(self,frame):
        if not maximized(frame):
            return False
        title=words(frame,(315,3,840,25)).lower()
        if self.app not in title or 'untitled' not in title:
            return False
        rows=list(cde['locate'](frame,self.icons,self.app))
        return bool(rows) and all(r['centers'] for r in rows)

    def cycle(self,package):
        self.position(157,217)
        start=self.shot('front-panel')
        suite=panel(start,package)
        self.activate(start,(suite[0],suite[1]-38),'arrow',1)
        opened=self.shot('drawer')
        positions=drawer(opened,package)
        self.activate(opened,positions[self.app],'launch',1)
        self.wait_for('launched',self.ready,120)
        content=self.edit()
        if self.app=='draw' and content!='rectangle':
            raise ValueError(content)
        self.click(1118,13)
        self.position(157,217)
        def minimized(frame):
            try:
                return panel(frame,package)==suite and bool(desktop_icon(frame,package,self.app))
            except ValueError:
                return False
        frame=self.wait_for('minimized',minimized,30)
        center=desktop_icon(frame,package,self.app)
        self.activate(frame,center,'restore',2)
        def intact(frame):
            if not self.ready(frame):
                return False
            try:
                return self.show_content(frame)==content
            except ValueError as error:
                # The Writer caret can be recognized as a trailing bar.
                # Require a fresh exact reading without stripping characters.
                if error.args!=(('unexpected Writer rendering',['12345','67890|']),):
                    raise
                return False
        self.wait_for('restored',intact,60)
        (self.folder/'front-panel.json').write_text(json.dumps(dict(
            app=self.app,package=self.evidence.package,suite=suite,launcher=positions[self.app],
            minimized=center,restored=content))+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=cde['apps'])
    parser.add_argument('--workspace-three',action='store_true')
    parser.add_argument('--choosers',action='store_true',
                        help='exercise Open and Save on the restored unsaved edit')
    for key in ('output','package','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    desk=Desktop(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        if args.workspace_three:
            desk.workspace_three(args.package)
        desk.cycle(args.package)
    if args.choosers:
        chooser=runpy.run_path(str(here/'exercise-chooser251.py'))['Chooser']
        output=args.output.parent/'choosers'
        resumed=chooser(args.vm,args.app,output)
        with resumed.monitor:
            resumed.icons=args.icons
            resumed.evidence=tools['Evidence'](output,args.inventory,args.vm,args.app,args.receipt)
            resumed.run(args.output)
