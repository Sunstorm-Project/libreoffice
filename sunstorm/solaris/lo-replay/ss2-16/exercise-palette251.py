# SPDX-License-Identifier: MPL-2.0
"""Activate native controller rows and require the effect to survive an ODF round trip."""
import argparse
import io
from hashlib import sha256
import runpy
import time
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
ns = docs['ns']
words = docs['words']
cases = {
    'writer': ('standardbar','InsertFieldCtrl','popupmenu/insertfield',
               'InsertPageNumberField','Page Number Field','page number field'),
    'calc': ('standardbar','RowOperations','popupmenu/row_operations',
             'InsertRowsBefore','Insert Rows Above','shifted formula'),
    'draw': ('toolbar','BasicShapes','toolbar/basicshapes',
             'BasicShapes.rectangle','Rectangle','rectangle'),
}


def verify(app,data):
    if app=='draw':
        return docs['verify'](app,data)
    with ZipFile(io.BytesIO(data)) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError('bad popup fixture archive')
        kind = 'text' if app=='writer' else 'spreadsheet'
        if z.read('mimetype')!=('application/vnd.oasis.opendocument.'+kind).encode():
            raise ValueError('wrong popup fixture type')
        root=ET.fromstring(z.read('content.xml'))
    if app=='writer':
        paragraphs=root.findall('office:body/office:text/text:p',ns)
        if [''.join(p.itertext()) for p in paragraphs]!=['12345','678901']:
            raise ValueError('unexpected text around page number')
        fields=root.findall('.//text:page-number',ns)
        if (len(fields)!=1 or fields[0] not in paragraphs[1].iter() or
                fields[0].text!='1' or fields[0].get('{'+ns['text']+'}select-page')!='current'):
            raise ValueError('expected one current-page field rendering the final digit')
    else:
        rows=root.findall('office:body/office:spreadsheet/table:table/table:table-row',ns)
        if len(rows)<3 or any(int(r.get('{'+ns['table']+'}number-rows-repeated',1))!=1 for r in rows[:3]):
            raise ValueError('wrong shifted row count')
        cells=[r.find('table:table-cell',ns) for r in rows[:3]]
        if any(c is None for c in cells):
            raise ValueError('missing shifted cell')
        if [c.get('{'+ns['office']+'}value') for c in cells]!=[None,'21','42']:
            raise ValueError('row insertion did not shift data')
        if cells[2].get('{'+ns['table']+'}formula')!='of:=[.A2]*2':
            raise ValueError('formula reference did not move')
    return cases[app][-1]


def first_row(frame,center,label,*,split=False):
    # Fixed 1152x900 CDE fixture. Exclude the anchor icon, popup border,
    # second row and neighbouring column. Read the entire caption.
    x,y=center
    if frame.size!=(1152,900) or x<9 or x+128>frame.width or y+32>frame.height:
        raise ValueError('unexpected popup placement')
    # Motif shifts a tall pane upward to fit the display. Require one
    # continuous two-pixel CDE top bevel before reading or clicking a row.
    edges=[i for i in range(y,y+12)
           if frame.crop((x+28,i,x+105,i+2)).getcolors()==[(154,(220,222,229))]]
    if len(edges)!=1:
        raise ValueError(('missing or ambiguous popup bevel',edges))
    top=edges[0]
    # The menu starts at the left edge of the activating control.
    # A 15px arrow has a different center offset than a 26px tool.
    # Keep the same four-pixel inset so the bevel cannot become text.
    left=x-(7 if split else 13)+4
    if words(frame,(left,top+4,x+128,top+21)).strip()!=label:
        raise ValueError(('unverified popup row',label))
    return x+25,top+13


def page_number_ink(frame):
    # Verified 749 Writer fixture, 100% zoom. Check both paragraphs,
    # field shading and the blank area below. The top margin rule at
    # y=219 changes shade on reopen. No digit or caret pixel is masked.
    if frame.size!=(1152,900):
        raise ValueError('unexpected Writer desktop size')
    ink=frame.crop((252,220,490,301)).convert('RGB')
    digest=sha256(ink.tobytes()).hexdigest()
    if digest not in (
        '523e179fe10984d037efb8e71a5cd65ecf8969baedcfd51269b48856d3acea71', # off
        'f39f48ac2d66a7b4df44546cf82fe0f0656eba87de373ffd4fb060ebb032f829', # after field
        '677331cc2fb86aab533773fdf87665f136c4d7600c8e8550251258f415908e40', # reopened
    ):
        raise ValueError(('unexpected page field pixels',digest))


class Popup(docs['Documents']):
    verify_saved=staticmethod(verify)

    def show_content(self,frame):
        if not self.selected:
            return super().show_content(frame)
        if self.app=='writer':
            page_number_ink(frame)
        elif self.app=='calc':
            cells=[words(frame,(78,y,117,y+14)).strip() for y in (167,183)]
            if cells!=['21','42']:
                raise ValueError(('missing shifted cells',cells))
        else:
            return super().show_content(frame)
        return cases[self.app][-1]

    def edit(self):
        self.selected=False
        if self.app!='draw':
            super().edit()
        if self.app=='calc':
            self.send('sendkey ctrl-home',1)
        bar,cmd,resource,child,label,want=cases[self.app]
        prefix='modules/s'+self.app+'/'
        self.child=self.evidence.resolve(prefix+resource+'.xml','.uno:'+child)
        self.parent=self.evidence.resolve(prefix+'toolbar/'+bar+'.xml','.uno:'+cmd,'native')
        _,rows=self.scan('popup-before')
        row,=[r for r in rows if r['source']==prefix+'toolbar/'+bar+'.xml' and r['command']=='.uno:'+cmd]
        (x,y),=row['centers']
        self.click(x,y,trace='popup')
        # Identify the first label relative to the exact toolbar occurrence.
        # Require the full caption before sending input to the posted pane.
        deadline=time.monotonic()+25
        while True:
            frame=self.shot('popup-menu')
            try:
                tx,ty=first_row(frame,(x,y),label)
                break
            except ValueError:
                if time.monotonic()>deadline:
                    raise
            time.sleep(.5)
        self.position(tx,ty)
        self.shot('popup-choice')
        try:
            self.send('mouse_button 1')
        finally:
            self.send('mouse_button 0',2)
        self.selected=True
        if self.app=='draw':
            self.editor('tool-selected')
            self.drag(540,350,170,136)
            self.send('sendkey esc',1)
        self.position(157,217)
        self.wait_content(self.editor('popup-first-effect'),want)
        self.show_content(self.editor('popup-effect'))
        return want

    def run_document(self):
        self.child=self.parent=None
        try:
            super().run_document()
        except Exception as exc:
            if self.parent and (self.folder/'popup-before.png').exists():
                self.shot('popup-failure')
                self.evidence.record(self.parent,'popup',cases[self.app][-1],str(exc) or type(exc).__name__,
                    'popup-before.png','popup-failure.png','failed' if self.selected else 'blocked')
            raise
        for entry,case in ((self.parent,'popup'),(self.child,'popup-choice')):
            self.evidence.record(entry,case,cases[self.app][-1],cases[self.app][-1],
                'popup-before.png','popup-effect.png','effect',
                artifacts=['popup-menu.png','popup-choice.png','roundtrip.json'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=cases)
    for key in ('output','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    desk=Popup(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.run_document()
