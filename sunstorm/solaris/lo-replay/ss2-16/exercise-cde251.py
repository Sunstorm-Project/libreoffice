# SPDX-License-Identifier: MPL-2.0
"""Check all three CDE actions on a disposable, capped SS2 desktop.

Run the installed /bin/ksh /mnt/cde251/open.sh first. Each action must
start in the same folder and return to it after closing a blank document.
"""
import argparse
import json
from pathlib import Path
import re
import runpy
import time

here = Path(__file__).resolve().parent
driver = runpy.run_path(str(here/'exercise-controls251.py'))
locate = runpy.run_path(str(here/'live-toolbar251.py'))['locate']
apps = ('writer','calc','draw')
colors = dict(blue=0x0000ff, green=0x00ff00, yellow=0xffff00, black=0, white=0xffffff)


def icon(frame, path):
    rows = re.findall(r'^"([^"]*)"',path.read_text(),re.M)
    w,h,count,depth = map(int,rows[0].split())
    if (w,h,depth)!=(32,32,1) or len(rows)!=1+count+h:
        raise ValueError(('invalid XPM',path))
    mapping = {}
    for row in rows[1:1+count]:
        role, value = row[1:].split()
        if role!='c':
            raise ValueError(row)
        if re.fullmatch(r'#[0-9a-fA-F]{6}',value):
            mapping[row[0]] = bytes.fromhex(value[1:])
        else:
            mapping[row[0]] = None if value=='None' else colors[value].to_bytes(3,'big')
    spans = []
    for y,row in enumerate(rows[1+count:]):
        if len(row)!=w:
            raise ValueError(row)
        x = 0
        while x<w:
            if mapping[row[x]] is None:
                x+=1
                continue
            begin=x
            data=bytearray()
            while x<w and mapping[row[x]] is not None:
                data+=mapping[row[x]]
                x+=1
            spans.append((begin,y,bytes(data)))
    # Transparency can show either the CDE selection or the folder background.
    # Verify every opaque pixel, independent of the folder's screen position.
    image = frame.convert('RGB').tobytes()
    stride = 3*frame.width
    ax,ay,needle = max(spans,key=lambda item:len(item[2]))
    hits = []
    pos = -1
    while True:
        pos = image.find(needle,pos+1)
        if pos<0:
            break
        start = pos-ay*stride-3*ax
        y,x = divmod(start,stride)
        if x%3 or x+3*w>stride or y<0 or y+h>frame.height:
            continue
        if all(image.startswith(data,start+j*stride+3*i) for i,j,data in spans):
            hits.append((x//3+w//2,y+h//2))
    if len(hits)!=1:
        raise ValueError(('expected one CDE action',path.name,hits))
    return hits[0]


def folder(frame, package):
    return {app:icon(frame,package/'cde251'/('Lo'+app.title()+'.m.pm')) for app in apps}


class Actions(driver['Desktop']):
    def wait_for(self, name, ready, timeout):
        deadline = time.monotonic()+timeout
        while True:
            frame=self.shot(name)
            if ready(frame):
                return frame
            if time.monotonic()>=deadline:
                raise TimeoutError(name)
            time.sleep(2)

    def cycle(self, app, prefix, package, icons, close):
        self.app=app
        self.position(4,4)
        positions=folder(self.shot(prefix+'-folder'),package)
        x,y=positions[app]
        self.position(x,y)
        target=self.shot(prefix+'-target')
        if folder_others(target,package,app)!= {a:p for a,p in positions.items() if a!=app}:
            raise ValueError('folder moved before click')
        before=self.folder/(prefix+'-folder.png')
        from PIL import Image,ImageChops
        with Image.open(before) as initial:
            rect=(x-8,y-8,x+8,y+8)
            if not ImageChops.difference(initial.crop(rect),target.crop(rect)).getbbox():
                raise ValueError('CDE pointer not at action')
        started=time.monotonic()
        for _ in range(2):
            try:
                self.send('mouse_button 1',.04)
            finally:
                self.send('mouse_button 0',.055)
        self.position(157,217)

        def ready(frame):
            if not driver['maximized'](frame):
                return False
            title=driver['words'](frame,(315,3,840,25)).lower()
            if app not in title or 'untitled' not in title:
                return False
            live=list(locate(frame,icons,app))
            return bool(live) and all(r['centers'] for r in live)
        self.wait_for(prefix+'-open',ready,120)
        elapsed=time.monotonic()-started
        if close:
            self.send('sendkey alt-f4',1)
            def returned(frame):
                if driver['maximized'](frame):
                    return False
                try:
                    return folder(frame,package)==positions
                except ValueError:
                    return False
            self.wait_for(prefix+'-returned',returned,45)
        with (self.folder/'launches.jsonl').open('a') as out:
            print(json.dumps(dict(app=app,case=prefix,center=[x,y],
                                  observed_after_seconds=round(elapsed,2),closed=close)),file=out)


def folder_others(frame,package,app):
    return {a:icon(frame,package/'cde251'/('Lo'+a.title()+'.m.pm')) for a in apps if a!=app}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('vm','package','icons','output'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--leave-open',choices=apps,help='launch one app for the control driver')
    args=parser.parse_args()
    desk=Actions(args.vm,args.leave_open,args.output)
    with desk.monitor:
        if args.leave_open:
            desk.cycle(args.leave_open,args.leave_open,args.package,args.icons,False)
        else:
            for run in (1,2):
                for app in apps:
                    desk.cycle(app,app+str(run),args.package,args.icons,True)
