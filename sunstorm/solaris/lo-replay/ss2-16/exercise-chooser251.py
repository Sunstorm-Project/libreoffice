# SPDX-License-Identifier: MPL-2.0
"""Open and cancel real Motif choosers on an unsaved disposable document.

Require the maximized untitled editor on the private capped test guest.
Opening a chooser counts only as that effect. Never credit file I/O here.
"""
import argparse
from pathlib import Path
import re
import runpy
import time
from PIL import ImageChops

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
tools = docs['tools']
words = tools['words']
commands = {'writer': '.uno:OpenFromWriter', 'calc': '.uno:OpenFromCalc', 'draw': '.uno:Open'}


def identify(frame, verb):
    text = words(frame, (0, 0, 1152, 900))
    if not re.search(r'\bFile\s+name\b', text, re.I) or not re.search(r'\bFile\s+type\b', text, re.I):
        raise ValueError('missing file name or type')
    if not re.search(r'\b' + verb + r'\b', text):
        raise ValueError('wrong chooser action')
    return tools['locate_word'](frame, 'Cancel')


class Chooser(docs['Documents']):
    def untitled(self, frame):
        if not re.search(r'Untitled\s+1\b', words(frame,(290,3,862,26))):
            raise ValueError('expected a disposable Untitled 1')

    def dialog(self, case, verb):
        self.position(157,217)
        for _ in range(12):
            frame = self.shot(case+'-dialog')
            try:
                self.cancel_at = identify(frame,verb)
            except ValueError:
                time.sleep(1)
                continue
            return verb + ' chooser with Cancel'
        raise ValueError('no verified '+verb+' chooser')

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

    def run(self):
        self.untitled(self.editor('blank'))
        content = self.edit()
        for trial in (1,2):
            for verb,command in [('Open',commands[self.app]),('Save','.uno:Save')]:
                case = verb.lower()+str(trial)
                self.exercise('standardbar',command,case,verb+' chooser with Cancel',
                              lambda before: self.dialog(case,verb))
                self.dismiss(case,verb,content)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=commands)
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    desk = Chooser(args.vm,args.app,args.output)
    with desk.monitor:
        desk.icons = args.icons
        desk.evidence = tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.run()
