# SPDX-License-Identifier: MPL-2.0
"""Exercise both history routes twice and verify the resulting private document."""
import argparse
from pathlib import Path
import runpy
import time

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))


class History(docs['Documents'],docs['shapes']['Shapes']):
    def history_list(self,cmd,response,want,observe):
        # The 26px main gadget, 2px gap and 15px adjacent arrow are an
        # indivisible group. Resolve its current location from actual icons.
        selectors=runpy.run_path(str(Path(__file__).with_name('exercise-toolbar-choice251.py')))
        source=f'modules/s{self.app}/toolbar/standardbar.xml'
        native=f'native/s{self.app}/standardbar'
        menu='Get'+cmd+'Strings'
        arrow=self.evidence.resolve(native+'/arrows','.uno:'+menu,'split')
        button=self.evidence.resolve(native+'/'+menu,'',response)
        case='history-list-'+cmd+'-'+response
        before,rows=self.scan(case+'-start')
        row,=[r for r in rows if r['source']==source and r['command']=='.uno:'+cmd]
        (x,y),=row['centers']
        result='blocked'
        actual='no click'
        target=cmd+' Actions'
        try:
            self.click(x+22,y,trace=case)
            result='failed'
            until=time.monotonic()+45
            while True:
                frame=self.shot(case+'-form')
                try:
                    actual=selectors['selector_title'](frame)
                except ValueError as e:
                    actual=str(e)
                if actual==target:
                    break
                if time.monotonic()>=until:
                    raise ValueError(('history window unavailable',target,actual))
                time.sleep(.5)
            result='effect'
        except Exception as e:
            actual=str(e)
            raise
        finally:
            self.shot(case+'-posted')
            self.evidence.record(arrow,case+'-open',target,actual,case+'-start.png',case+'-posted.png',result)
        result='blocked'
        actual='response not clicked'
        try:
            left,_,right,bottom=selectors['selector_bounds'](frame)
            x,y=docs['tools']['caption_point'](frame,(left+3,bottom-34,right-3,bottom-5),response)
            self.position(x,y)
            try:
                self.send('mouse_button 1',.25)
                self.shot(case+'-response')
            finally:
                self.send('mouse_button 0',2)
            result='failed'
            self.position(157,217)
            self.editor(case+'-focused')
            self.expected_shape=want
            actual=observe(before)
            if actual!=want:
                raise ValueError((case,want,actual))
            result='effect'
        except Exception as e:
            actual=str(e)
            raise
        finally:
            self.shot(case+'-result')
            self.evidence.record(button,case,want,actual,case+'-posted.png',case+'-result.png',result)

    def split_history(self,undo,redo,observe):
        self.history_list('Undo','Cancel',redo,observe)
        self.history_list('Undo','Undo',undo,observe)
        self.history_list('Redo','Cancel',undo,observe)
        self.history_list('Redo','Redo',redo,observe)

    def history(self,undo,redo,observe,prefix=''):
        super().history(undo,redo,observe,prefix)
        self.split_history(undo,redo,observe)

    def type_keys(self,keys):
        for key in keys.split():
            self.send('sendkey '+key,1.5 if key=='ret' else .2)

    def writer_history(self):
        region=(256,220,490,238)
        def read(before):
            frame=self.editor('writer-state')
            area=frame.crop(region)
            # A caret at the start can blink. Require no ink after it.
            if area.crop((2,0,area.width,area.height)).getextrema()==((255,255),)*3:
                return 'empty'
            return self.writer_lines('history-line',('12345',))
        if read(None)!='empty':
            raise ValueError('expected empty first line')
        self.type_keys('1 2 3 4 5')
        time.sleep(1)
        if read(None)!='12345':
            raise ValueError('typed digits missing')
        self.history('empty','12345',read)
        self.type_keys('ctrl-end ret 6 7 8 9 0')
        if self.writer_lines('history-result',('12345 67890',))!='12345 67890':
            raise ValueError('history did not restore editable text')
        return 'two paragraphs'

    def calc_history(self):
        self.type_keys('2 1 ret')
        if self.cell('original')!='21':
            raise ValueError('initial A1 did not commit')
        self.type_keys('ctrl-home 9 8 7 ret')
        if self.cell('replacement')!='987':
            raise ValueError('A1 did not change')
        self.history('21','987',lambda before:self.cell('A1-history'))
        self.type_keys('ctrl-z ctrl-home down equal shift-a 1 shift-8 2 ret')
        return self.show_content(self.editor('history-result'))

    def edit(self):
        if self.app=='writer':
            return self.writer_history()
        if self.app=='calc':
            return self.calc_history()
        # Exercise disabled Undo/Redo, lines, ellipses, rectangle and clipboard.
        self.run_shapes()
        if not self.edit_menu_clipboard:
            # The last Paste restored the rectangle. Undo just that Paste.
            self.split_history('empty','rectangle',
                lambda before:self.verify('shape-history',self.expected_shape))
        return self.await_shape('history-result','rectangle')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=docs['exts'])
    for key in ('output','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--edit-menu',action='store_true')
    args=parser.parse_args()
    if args.edit_menu and args.app!='draw':
        parser.error('only Draw has separate shape clipboard routes')
    desk=History(args.vm,args.app,args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.edit_menu_clipboard=args.edit_menu
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.run_document()
