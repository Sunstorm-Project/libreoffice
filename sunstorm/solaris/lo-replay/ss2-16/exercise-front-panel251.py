# SPDX-License-Identifier: MPL-2.0
"""Verify launch, minimize and restore on an empty disposable CDE workspace.

Use /bin/ksh /mnt/cde251/open.sh --test-panel and restart dtwm first.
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
    centers=cde['folder'](frame.crop((0,start,1152,900)),package)
    xs=[centers[app][0] for app in cde['apps']]
    if any(b-a<32 for a,b in zip(xs,xs[1:])) or len({v[1] for v in centers.values()})!=1:
        raise ValueError('expected ordered Front Panel controls')
    return {app:(x,y+start) for app,(x,y) in centers.items()}


def desktop_icon(frame,package,app):
    # Exclude the Front Panel so its launcher cannot satisfy the restore test.
    return cde['icon'](frame.crop((0,0,1152,807)),package/'cde251'/('Lo'+app.title()+'.m.pm'))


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
        positions=panel(start,package)
        # A second copy of the art, e.g. in a File Manager folder, makes
        # it unsafe to identify a newly iconified window by its artwork.
        if cde['folder'](start,package)!=positions:
            raise ValueError('ambiguous desktop launch controls')
        self.activate(start,positions[self.app],'launch',1)
        self.wait_for('launched',self.ready,120)
        content=self.edit()
        if self.app=='draw' and content!='rectangle':
            raise ValueError(content)
        self.click(1118,13)
        self.position(157,217)
        def minimized(frame):
            try:
                return panel(frame,package)==positions and bool(desktop_icon(frame,package,self.app))
            except ValueError:
                return False
        frame=self.wait_for('minimized',minimized,30)
        center=desktop_icon(frame,package,self.app)
        self.activate(frame,center,'restore',2)
        restored=self.wait_for('restored',self.ready,60)
        if self.show_content(restored)!=content:
            raise ValueError('edit lost on restore')
        (self.folder/'front-panel.json').write_text(json.dumps(dict(
            app=self.app,package=self.evidence.package,launcher=positions[self.app],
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
