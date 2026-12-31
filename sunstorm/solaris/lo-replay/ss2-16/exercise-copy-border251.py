# SPDX-License-Identifier: MPL-2.0
"""Sample the copied cells and native dashed outline in a disposable SS2 Calc session."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import secrets
import time
from PIL import Image

clip=runpy.run_path(str(Path(__file__).with_name('exercise-clipboard251.py')))
docs=clip['docs']


def pixels(frame,row):
    if frame.size!=(1152,900) or row not in (0,1):
        raise ValueError('expected 8-bit SS2 two-row fixture')
    def ink(y):
        return sum(n for n,color in frame.crop((80,y,116,y+12)).getcolors() if max(color)<120)
    y=165+16*row
    edge=frame.crop((40,y,100,y+1))
    return ink(152),ink(168),sha256(edge.tobytes()).hexdigest()


class Probe(clip['Clipboard']):
    def configure(self,template,mode):
        content=template.read_bytes()
        end=b'</oor:items>'
        if mode=='installed':
            defaults=runpy.run_path(str(Path(__file__).resolve().parents[1]/'media251/motif-profile251.py'))
            if content.count(b'AllowAnimatedOthers')!=1 or defaults['stationary'].encode() not in content:
                raise ValueError('missing or ambiguous installed SS2 default')
            self.changes=[]
            self.mode=mode
            return
        if content.count(end)!=1 or b'AllowAnimatedOthers' in content:
            raise ValueError('unexpected base profile')
        item=('<item oor:path="/org.openoffice.Office.Common/Accessibility">'
              '<prop oor:name="AllowAnimatedOthers" oor:op="fuse"><value>'
              +{'system':'0','off':'1'}[mode]+'</value></prop></item>')
        expected=content.replace(end,item.encode()+end)
        state='/var/tmp/lo251suite.'+str(secrets.randbelow(10**9))
        cmd='sed \'s|</oor:items>|'+item+'</oor:items>|\' /mnt/lean-profile.xcu >registrymodifications.xcu'
        commands=['umask 077 && mkdir '+state+' && cd '+state+
                  ' && mkdir profile && cd profile && mkdir user && cd user && echo prepared >/dev/cua/a',
                  cmd+' && echo set >/dev/cua/a',
                  'SST251_SESSION_HOME='+state+' && SST251_PROFILE_MODE=reuse && '
                  'export SST251_SESSION_HOME SST251_PROFILE_MODE && '
                  'cat registrymodifications.xcu >/dev/cua/a']
        for i,(command,ack) in enumerate(zip(commands,(b'prepared\n',b'set\n',end+b'\n'),strict=True)):
            if len(command)>=256:
                raise ValueError(('terminal line too long',len(command)))
            serial=self.vm/'serial.log'
            offset=serial.stat().st_size
            self.shell(command,'profile'+str(i))
            deadline=time.monotonic()+20
            while True:
                with serial.open('rb') as stream:
                    stream.seek(offset)
                    data=stream.read().replace(b'\r',b'')
                if ack in data:
                    break
                if time.monotonic()>deadline:
                    self.shot('profile'+str(i)+'-failed')
                    raise ValueError(('profile setup failed',i))
                time.sleep(.2)
        checked=data
        if checked!=expected:
            raise ValueError('guest profile did not match')
        (self.folder/'verified.xcu').write_bytes(checked)
        self.changes=[]
        self.mode=mode

    def observe_source(self,case,row):
        self.position(157,217)
        start=time.monotonic()
        prior=None
        frames=missing=0
        edges=set()
        with (self.folder/(case+'.jsonl')).open('x') as log:
            while time.monotonic()-start<6:
                self.send('screendump screen.ppm',0)
                with Image.open(self.vm/'screen.ppm') as image:
                    frame=image.convert('RGB')
                stamp=time.monotonic()-start
                state=pixels(frame,row)
                if state!=prior:
                    frame.save(self.folder/(case+'-'+str(frames)+'.png'))
                    prior=state
                a,b,edge=state
                print(json.dumps([stamp,a,b,edge]),file=log,flush=True)
                edges.add(edge)
                frames+=1
                missing+=int((a,b)!=(33,43))
                time.sleep(.055)
        record=dict(case=case,mode=self.mode,frames=frames,missing=missing,edges=len(edges))
        self.changes.append(record)
        print(record,flush=True)

    def run(self):
        self.run_document()
        if len(self.changes)!=6 or min(r['frames'] for r in self.changes)<24:
            raise ValueError('incomplete observation')
        (self.folder/'samples.json').write_text(json.dumps(self.changes,indent=2))
        if any(r['missing'] for r in self.changes):
            raise ValueError('source ink changed while idle')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('system','off','installed'))
    for name in ('template','vm','output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Probe(args.vm,'calc',args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,'calc',args.receipt)
        desk.configure(args.template,args.mode)
        desk.run()
