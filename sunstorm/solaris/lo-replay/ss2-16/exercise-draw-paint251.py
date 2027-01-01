# SPDX-License-Identifier: MPL-2.0
"""Exercise both Draw line-color locations, line width and fill on a rectangle."""
import argparse
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

choices=runpy.run_path(str(Path(__file__).with_name('exercise-toolbar-choice251.py')))
docs=choices['fmt']['docs']
page=docs['shapes']['page']
ns=dict(docs['ns'],svg='urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0')


def check(data,line):
    docs['verify']('draw',data)
    with ZipFile(io.BytesIO(data)) as archive:
        root=ET.fromstring(archive.read('content.xml'))
    shape,=root.find('office:body/office:drawing/draw:page',ns)
    name=shape.get('{'+ns['draw']+'}style-name')
    style,=[s for s in root.findall('office:automatic-styles/style:style',ns)
            if s.get('{'+ns['style']+'}family')=='graphic'
            and s.get('{'+ns['style']+'}name')==name]
    props=style.find('style:graphic-properties',ns)
    width=props.get('{'+ns['svg']+'}stroke-width','')
    scale={'cm':Decimal(10),'mm':Decimal(1),'in':Decimal('25.4')}
    if width[-2:] not in scale or Decimal(width[:-2])*scale[width[-2:]]!=Decimal('2.5'):
        raise ValueError(('unexpected width',width))
    actual={'LineWidth':width,'FillColor':props.get('{'+ns['draw']+'}fill-color','').lower(),
            'XLineColor':props.get('{'+ns['svg']+'}stroke-color','').lower()}
    if actual['XLineColor']!='#'+line or actual['FillColor']!='#ff8000':
        raise ValueError(('unexpected colors',actual))
    if any(props.get('{'+ns['draw']+'}'+k)=='none' for k in ('stroke','fill')):
        raise ValueError('invisible paint')
    return actual


class Paint(choices['Selectors']):
    def paper(self,name,expected=None):
        self.position(157,217)
        end=time.monotonic()+15
        last=None
        while True:
            pixels=self.editor(name).crop(page).tobytes()
            if pixels==last and (expected is None or pixels==expected):
                return pixels
            if time.monotonic()>end:
                raise ValueError(('unstable or incorrect drawing',name))
            last=pixels
            time.sleep(.5)

    def run_paint(self,bar):
        line='ff0000' if bar=='toolbar' else '00a933'
        changes=[('drawingobjectbar','LineWidth','Line Width','2.50','4.75'),
                 (bar,'XLineColor','Line Color',line,'0000ff'),
                 ('toolbar','FillColor','Fill Color','ff8000','ffff00')]
        launch=self.fixture_command()
        self.open_file('initial',launch('saved',initial=True))
        self.line_and_filling()
        self.blank_paper()
        self.edit()
        plain=self.paper('plain')
        events=[]
        verified=None
        try:
            for source,cmd,title,value,other in changes:
                for answer,text in [('Apply',value),('Cancel',other)]:
                    self.click(625,415)
                    if self.paper(cmd+answer+'-selection')==plain:
                        raise ValueError(('missing selection',cmd))
                    self.activate(len(events),cmd,answer,events,source,title,text)
                    self.send('sendkey esc',1)
                    current=self.paper(cmd+answer+'-result',plain if answer=='Cancel' else None)
                    if answer=='Apply' and plain==current:
                        raise ValueError(('unchanged rendering',cmd))
                    plain=current
            self.send('sendkey ctrl-s',12)
            saved=self.close_file('saved')
            actual=check(saved,line)
            self.open_file('reopen',launch('returned'))
            self.line_and_filling(reopened=True)
            self.paper('restored',plain)
            if self.close_file('returned')!=saved:
                raise ValueError('changed drawing on reopening')
            (self.folder/'selectors.json').write_text(json.dumps(dict(
                bar=bar,sha256=sha256(saved).hexdigest(),paint=actual))+'\n')
            verified=[actual[cmd] for _,cmd,*_ in changes for _ in range(2)]
        finally:
            self.record_choices(events,verified)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('bar',choices=('toolbar','drawingobjectbar'))
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Paint(args.vm,'draw',args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.run_paint(args.bar)
