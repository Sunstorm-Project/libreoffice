# SPDX-License-Identifier: MPL-2.0
"""Locate Writer pagination and statistics changes around a real sampled save."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import runpy
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

here=Path(__file__).resolve().parent
large=runpy.run_path(str(here/'exercise-large-writer251.py'))
docs=large['docs']
target=(132,83468,579223)


def counts(text):
    match=re.search(r'Page\s+1\s+of\s+(\d+)\D+?([\d,]+) words,\s+([\d,]+) characters',text)
    return tuple(int(s.replace(',','')) for s in match.groups()) if match else None


def statistics(data):
    with ZipFile(io.BytesIO(data)) as z:
        root=ET.fromstring(z.read('meta.xml'))
        tag='{urn:oasis:names:tc:opendocument:xmlns:meta:1.0}'
        item,=root.iter(tag+'document-statistic')
        breaks=sum(1 for _ in ET.fromstring(z.read('content.xml')).iter(
            '{'+docs['ns']['text']+'}soft-page-break'))
    return dict(pages=int(item.get(tag+'page-count')),words=int(item.get(tag+'word-count')),
                characters=int(item.get(tag+'character-count')),soft_breaks=breaks)


class Layout(large['LargeWriter']):
    profile=False

    def watch(self):
        raw=(self.vm/'serial.log').read_bytes()[self.offset:]
        numbers=re.findall(rb'(?m)^watch251 (\d+)\r?$',raw)
        if not numbers:
            raise ValueError('no guest sampling marks')
        return int(numbers[-1])

    def observe(self,stage,frame):
        observed=time.monotonic()
        sample=self.watch()
        crop=frame.crop((5,878,360,898))
        pixels=crop.tobytes()
        if pixels!=self.previous:
            self.previous=pixels
            self.caption=docs['words'](frame,(37,878,360,898)).strip()
            self.values=counts(self.caption)
            self.image='footer-%04d.png'%self.serial
            crop.save(self.folder/self.image)
        row=dict(stage=stage,seconds=round(observed-self.start,3),watch=sample,
                 text=self.caption,counts=self.values,image=self.image)
        with (self.folder/'layout.jsonl').open('a') as stream:
            print(json.dumps(row),file=stream)
        self.serial+=1
        return self.values

    def settle(self,stage):
        start=time.monotonic()
        first=None
        while True:
            frame=self.shot(stage)
            values=self.observe(stage,frame)
            if values==target:
                if first is None:
                    first=time.monotonic()
                elif time.monotonic()-first>=5:
                    print(stage,'target held for five seconds',flush=True)
                    return
            else:
                first=None
            if time.monotonic()-start>480:
                raise TimeoutError((stage,'did not observe sustained counts',target,values))
            time.sleep(1)

    def wait_until(self,step,visible,timeout):
        if step=='edited':
            self.start=time.monotonic()
            self.serial=0
            self.previous=None
        if step in ('edited','saving','saved-page'):
            def tracked(frame):
                self.observe(step,frame)
                return visible(frame)
            super().wait_until(step,tracked,timeout)
            if step=='edited' and self.timing=='settled':
                self.settle('before-save')
            if step=='saved-page':
                self.observe('page-return',frame=self.shot('page-return'))
        else:
            super().wait_until(step,visible,timeout)

    def close_file(self,name,*,timeout=70):
        if name=='saved':
            self.settle('after-save')
        data=super().close_file(name,timeout=timeout)
        if name=='saved':
            info=statistics(data)
            print('archive',info,flush=True)
            (self.folder/'archive.json').write_text(json.dumps(info)+'\n')
            self.shell('cat /var/tmp/lo251.*/process.log >/dev/cua/a && echo samplerend >/dev/cua/a',
                       'read-samples')
            deadline=time.monotonic()+30
            while True:
                raw=(self.vm/'serial.log').read_bytes()[self.offset:]
                if raw.replace(b'\r',b'').endswith(b'samplerend\n'):
                    break
                if time.monotonic()>deadline:
                    raise ValueError('missing sample table')
                time.sleep(.5)
            (self.folder/'sample-serial.log').write_bytes(raw)
        return data


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','source'):
        parser.add_argument(name,type=Path)
    parser.add_argument('timing',choices=('immediate','settled'))
    args=parser.parse_args()
    os.environ['SST251_SAVE_SAMPLE']='1'
    desk=Layout(args.vm,'writer',args.output)
    desk.timing=args.timing
    desk.icons=args.icons
    with desk.monitor:
        desk.run_large(args.source)
    runpy.run_path(str(here/'save-usage251.py'))['usage'](args.output)
