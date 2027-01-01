# SPDX-License-Identifier: MPL-2.0
"""Save to and open from a fresh private SS2 directory through actual file dialogs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import secrets
import time

chooser=runpy.run_path(str(Path(__file__).with_name('exercise-chooser251.py')))
docs=chooser['docs']
tools=chooser['tools']
dialog='fps/ui/explorerfiledialog.ui'


def launch(app,token,stage):
    if stage not in ('saved','returned') or not re.fullmatch('[a-f0-9]{8}',token):
        raise ValueError('invalid private chooser request')
    ext=docs['exts'][app]
    return f'/bin/ksh /mnt/session251.sh chooser {token} {ext} {stage} {secrets.token_hex(4)}'


def filename_field(frame,verb):
    # Require the focused Motif text field alongside File name. The two
    # CDE widths previously captured for this row differ by over 500 px.
    x,y=chooser['identify'](frame,verb)
    edge=(178,77,122)
    pixels=frame.load()
    marks=[]
    for j in range(y-230,y-190):
        if all(pixels[k,j]==edge for k in range(x-36,x+64)):
            marks.append(j)
    if len(marks)!=2 or not 20<=marks[1]-marks[0]<=32:
        raise ValueError(('file name field not focused',marks))
    return x-35,(marks[0]+marks[1])//2


class FileIO(chooser['Chooser']):
    def submit(self,verb,stage,expected,prior):
        command=chooser['commands'][self.app] if verb=='Open' else '.uno:Save'
        case='choose-'+verb.lower()
        self.exercise('standardbar',command,case,verb+' chooser with Cancel',
                      lambda before:self.dialog(case,verb))
        action=self.evidence.resolve(dialog,'','open')
        before=self.shot(case+'-ready')
        x,y=filename_field(before,verb)
        # Both actions start with a focused native field. Replace any
        # suggested name, including a suffix beyond the initial selection.
        for key in ('end','shift-home','backspace'):
            self.send('sendkey '+key,.3)
        cleared=self.shot(case+'-empty')
        if filename_field(cleared,verb)!=(x,y):
            raise ValueError('file name focus moved')
        if cleared.crop((x+7,y-6,x+104,y+6)).convert('L').histogram()[0]:
            raise ValueError('suggested filename remains')
        filename=f'/var/tmp/ss{self.token}/sample.'+docs['exts'][self.app]
        for char in filename:
            self.send('sendkey '+{'/':'slash','.':'dot'}.get(char,char),.18)
        entered=self.shot(case+'-entered')
        if filename_field(entered,verb)!=(x,y):
            raise ValueError('file name focus lost')
        if entered.crop((x+7,y-6,x+104,y+6)).convert('L').histogram()[0]<25:
            raise ValueError('filename did not appear')
        cx,cy=chooser['identify'](entered,verb)
        if (cx,cy)!=self.cancel_at:
            raise ValueError('file action row moved')
        outcome='failed'
        wanted=verb+' sample.'+docs['exts'][self.app]+' with '+expected
        artifacts=[case+'-empty.png',case+'-entered.png']
        try:
            self.position(cx-90,cy)
            try:
                self.send('mouse_button 1')
                # The toolbar press is already signed as case-pressed.png.
                self.shot(case+'-accept-pressed')
                artifacts.append(case+'-accept-pressed.png')
            finally:
                self.send('mouse_button 0',1)
            self.position(157,217)
            deadline=time.monotonic()+100
            while True:
                frame=self.shot(case+'-result')
                if tools['desktop']['maximized'](frame):
                    title=tools['words'](frame,(300,3,855,25)).lower()
                    if self.app in title and 'sample' in title:
                        break
                if time.monotonic()>=deadline:
                    raise TimeoutError('named editor did not return after '+verb)
                time.sleep(1)
            self.wait_content(frame,expected)
            self.shot(case+'-visible')
            artifacts.append(case+'-visible.png')
            data=self.close_file(stage)
            if self.verify_saved(self.app,data)!=expected:
                raise ValueError('archive did not contain the edit')
            if prior is not None and data!=prior:
                raise ValueError('Open changed the saved file')
            artifacts.append(stage+'.'+docs['exts'][self.app])
            observed=wanted
            outcome='effect'
            return data
        except Exception as error:
            observed=repr(error)
            raise
        finally:
            if not (self.folder/(case+'-result.png')).exists():
                self.shot(case+'-result')
            self.evidence.record(action,case+'-accept',wanted,observed,
                                 case+'-ready.png',case+'-result.png',outcome,artifacts=artifacts)

    def round_trip(self):
        if not self.private_fixture():
            raise ValueError('requires private installed session media')
        self.token=secrets.token_hex(4)
        first=self.open_file('blank',launch(self.app,self.token,'saved'),untitled=True)
        self.untitled(first)
        expected=self.edit()
        saved=self.submit('Save','saved',expected,None)
        second=self.open_file('fresh',launch(self.app,self.token,'returned'),untitled=True)
        self.untitled(second)
        self.submit('Open','returned',expected,saved)
        (self.folder/'files.json').write_text(json.dumps(dict(app=self.app,content=expected,
            package=self.evidence.package,sha256=sha256(saved).hexdigest()))+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=chooser['commands'])
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=FileIO(args.vm,args.app,args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.round_trip()
