# SPDX-License-Identifier: MPL-2.0
"""Verify launch, minimize and restore on an empty disposable CDE workspace.

Install with install-ufs251.py --panel before logging in.
Requires the test Front Panel, no other editor, 1:1 pointer movement
and a clear desktop. Leave the unsaved edit open for further checks.
"""
import argparse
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

    def activate(self,frame,center,name,count):
        x,y=center
        self.position(x,y)
        target=self.shot(name+'-pointer')
        area=x-8,y-8,x+8,y+8
        if not ImageChops.difference(frame.crop(area),target.crop(area)).getbbox():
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
    for key in ('output','package','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    desk=Desktop(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.cycle(args.package)
