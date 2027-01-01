# SPDX-License-Identifier: MPL-2.0
"""Open and cancel real Motif choosers on an unsaved disposable document.

Require the maximized untitled editor on the private capped test guest.
Opening a chooser counts only as that effect. Never credit file I/O here.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import time
from PIL import Image, ImageChops

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
tools = docs['tools']
words = tools['words']
commands = {'writer': '.uno:OpenFromWriter', 'calc': '.uno:OpenFromCalc', 'draw': '.uno:Open'}


# Complete enabled File captions, including the mnemonic and trailing
# whitespace. The title of the Save dialog alone cannot distinguish Save
# from Save As. Match the posted entry before pressing any button.
file_labels={
    'open':'1fcc240dfbc4dad6099d603d306d857d95d166aa13b9e1dbf6b97d3b8c8b8a6a',
    'save':'fc2a485eefba7897d3b4f0dd5ff87bfcc4f97a3efa729dd41baa49d25debc946',
    'save-as':'43013b456971bb9cf12f75f43575b6847eee4afd3625ab46a5d44185fc0cd992',
}


def file_row(frame,span,key,pane):
    left=pane(frame,span)
    ink=frame.crop((left+15,0,left+155,480)).convert('L').point(lambda p:255 if p==0 else 0)
    matches=[y for y in range(61,470)
             if sha256(ink.crop((0,y-9,140,y+10)).tobytes()).hexdigest()==file_labels[key]]
    if len(matches)!=1:
        raise ValueError(('missing or ambiguous File caption',key,matches))
    return matches[0]


def identify(frame, verb):
    # Anchor to the active CDE frame. A whole-screen OCR pass merges the
    # toolbar, file listing and labels and may find Cancel in a filename.
    if frame.size != (1152, 900) or verb not in ('Open', 'Save'):
        raise ValueError('unexpected chooser configuration')
    active = (178, 77, 122)
    edges = [i for i in range(frame.width) if frame.getpixel((i,450)) == active]
    if not edges or not edges[0] < 576 < edges[-1]:
        raise ValueError('no centered active chooser')
    x, right = edges[0], edges[-1]
    border = [i for i in range(frame.height)
              if frame.getpixel((x,i)) == frame.getpixel((right,i)) == active]
    if not border or not border[0] < 450 < border[-1] or border[-1]-border[0] < 280:
        raise ValueError('missing chooser frame')
    # A change in the editable row metrics moves the top and bottom
    # independently. Never derive the title from a fixed dialog height.
    top, y = border[0], border[-1]
    mid = (x+right)//2
    title = words(frame,(mid-50,top+2,mid+50,top+21)).strip()
    if title != ('Open' if verb == 'Open' else 'Save as'):
        raise ValueError(('unexpected chooser title', title))
    for label, rect in [('File name:', (4,-248,85,-216)),
                        ('File type:', (4,-211,85,-180)),
                        (verb, (10,-34,86,-4)), ('Cancel', (91,-34,179,-4))]:
        a,b,c,e = rect
        actual = words(frame, (x+a,y+b,x+c,y+e)).strip()
        if actual != label:
            raise ValueError((label, actual))
    return x+135,y-19


class Chooser(docs['Documents']):
    restored_text=None

    def show_content(self,frame):
        if self.restored_text is not None:
            # CDE may keep the insertion caret visible across all OCR
            # samples. Require a pixel match to this launch's verified
            # text, with only the exact solid 2x17 caret permitted.
            actual=frame.crop((252,219,490,301)).convert('RGB')
            expected=self.restored_text.copy()
            if actual.tobytes()!=expected.tobytes():
                expected.paste((0,0,0),(42,18,44,35))
                if actual.tobytes()!=expected.tobytes():
                    raise ValueError('Writer text changed after restore')
            return 'two paragraphs'
        return super().show_content(frame)

    def untitled(self, frame):
        if not re.search(r'Untitled\s+1\b', words(frame,(290,3,862,26))):
            raise ValueError('expected a disposable Untitled 1')

    def dialog(self, case, verb):
        self.position(157,217)
        for _ in range(12):
            frame = self.shot(case+'-dialog')
            try:
                self.cancel_at = identify(frame,verb)
            except ValueError as error:
                last = error
                time.sleep(1)
                continue
            return verb + ' chooser with Cancel'
        raise ValueError('no verified '+verb+' chooser') from last

    def dismiss(self, case, verb, content):
        entry = self.evidence.resolve('fps/ui/explorerfiledialog.ui','','cancel')
        expected = 'untitled ' + content
        outcome = 'blocked'
        try:
            x,y = self.cancel_at
            before = self.shot(case+'-cancel-ready')
            if identify(before,verb) != (x,y):
                raise ValueError('Cancel moved')
            self.position(x,y)
            target = self.shot(case+'-target-cancel')
            area = (x-8,y-8,x+8,y+8)
            if not ImageChops.difference(before.crop(area),target.crop(area)).getbbox():
                raise ValueError('pointer missed Cancel')
            outcome = 'failed'
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',2)
            self.position(157,217)
            frame = self.editor(case+'-closed')
            self.untitled(frame)
            if 'Cancel' in words(frame,(0,45,1152,873)):
                raise ValueError('dialog still present')
            try:
                observed = 'untitled ' + self.show_content(frame)
            except ValueError as error:
                # A blinking insertion caret can touch the last digit. Require
                # an exact second reading, never strip punctuation from text.
                if self.app != 'writer' or error.args != (('unexpected Writer rendering',
                                                         ['12345','67890|']),):
                    raise
                time.sleep(.5)
                frame = self.editor(case+'-blink')
                self.untitled(frame)
                observed = 'untitled ' + self.show_content(frame)
            if observed != expected:
                raise ValueError(observed)
            outcome = 'cancelled'
        except Exception as error:
            observed = str(error)
            raise
        finally:
            self.shot(case+'-returned')
            self.evidence.record(entry,case+'-cancel',expected,observed,
                                 case+'-dialog.png',case+'-returned.png',outcome)

    def save_as(self,case,content):
        palette=runpy.run_path(str(Path(__file__).with_name('exercise-palette251.py')))
        entry=self.evidence.resolve(f'native/s{self.app}/SaveAsMenu','.uno:SaveAs','Save As...')
        _,_,point=self.split_button('.uno:Save','.uno:SaveAsMenu',case,'Save As...',
            lambda frame,center:palette['first_row'](frame,center,'Save As...',split=True))
        outcome,actual='blocked','no selection'
        expected='Save chooser with Cancel'
        try:
            self.position(*point)
            self.shot(case+'-choice')
            outcome='failed'
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',2)
            actual=self.dialog(case,'Save')
            if actual!=expected:
                raise ValueError((expected,actual))
            outcome='effect'
        except Exception as error:
            actual=str(error)
            raise
        finally:
            self.shot(case+'-after')
            self.evidence.record(entry,case,expected,actual,case+'-posted.png',
                                 case+'-after.png',outcome)
        self.dismiss(case,'Save',content)

    def file_menu(self,content):
        bars=runpy.run_path(str(Path(__file__).with_name('exercise-headings251.py')))
        for key,command in [('open',commands[self.app]),('save','.uno:Save'),('save-as','.uno:SaveAs')]:
            case='file-'+key
            verb='Open' if key=='open' else 'Save'
            span=bars['headings'](self.app,self.editor(case+'-bar'))[0]
            def heading(before):
                if bars['headings'](self.app,before)[0]!=span:
                    raise ValueError('File heading moved')
                return sum(span)//2
            self.choose_menu('.uno:PickList',command,case,verb+' chooser with Cancel',
                             lambda before:self.dialog(case,verb),heading,
                             lambda menu:file_row(menu,span,key,bars['pane']))
            self.dismiss(case,verb,content)

    def run(self,restored=None):
        if restored is None:
            self.untitled(self.editor('blank'))
            content = self.edit()
        else:
            record=json.loads((restored/'front-panel.json').read_text())
            if record['app']!=self.app or record['package']!=self.evidence.package:
                raise ValueError('wrong restored editor or package')
            content=record['restored']
            if content!={'writer':'two paragraphs','calc':'21 and formula 42',
                         'draw':'rectangle'}[self.app]:
                raise ValueError('wrong restored fixture')
            if self.app=='writer':
                with Image.open(restored/'restored.png') as reference:
                    self.untitled(reference)
                    if super().show_content(reference)!=content:
                        raise ValueError('unverified Writer reference')
                    self.restored_text=reference.crop((252,219,490,301)).convert('RGB')
                    if self.restored_text.crop((42,18,44,35)).getcolors()!=[(34,(255,255,255))]:
                        raise ValueError('reference caret region not empty')
            # Recheck the actual editor. Never launch another instance or
            # edit twice when following a minimize/restore cycle.
            for i in range(4):
                frame=self.editor('resumed'+str(i))
                self.untitled(frame)
                try:
                    if self.show_content(frame)==content:
                        break
                except ValueError:
                    if self.app!='writer':
                        raise
                time.sleep(.5)
            else:
                raise ValueError('restored editor content missing')
        for trial in (1,2):
            for verb,command in [('Open',commands[self.app]),('Save','.uno:Save')]:
                case = verb.lower()+str(trial)
                self.exercise('standardbar',command,case,verb+' chooser with Cancel',
                              lambda before: self.dialog(case,verb))
                self.dismiss(case,verb,content)
            self.save_as("save-as"+str(trial),content)
        self.file_menu(content)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restored',type=Path,help='completed exercise-front-panel251 output')
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=commands)
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    desk = Chooser(args.vm,args.app,args.output)
    with desk.monitor:
        desk.icons = args.icons
        desk.evidence = tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.run(args.restored)
