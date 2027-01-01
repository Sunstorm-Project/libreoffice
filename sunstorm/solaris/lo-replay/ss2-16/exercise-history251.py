# SPDX-License-Identifier: MPL-2.0
"""Exercise both history routes twice and verify the resulting private document."""
import argparse
import json
from pathlib import Path
from hashlib import sha256
import runpy
import time

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))


def writer_ink(frame):
    # Fixed 100% blank Writer ODF fixture. Measure the ink independently
    # of OCR. The caret blinks at the end of the line, so count only the
    # interior of the five digits, and report its column separately.
    if frame.size!=(1152,900):
        raise ValueError('unexpected history desktop size')
    def count(rect):
        # Writer glyph edges are antialiased on the 8-bit desktop.
        return sum(frame.crop(rect).convert('L').histogram()[:128])
    # Report the full extent of non-white rows as well. Selection
    # highlights can be lighter than the glyph threshold.
    rows=[y for y in range(237,254)
          if frame.crop((256,y,296,y+1)).convert('RGB').getextrema()!=((255,255),)*3]
    return dict(last_visible_row=rows[-1] if rows else None,first=count((257,224,292,234)),second=count((257,241,292,251)),
                end_column=count((294,237,295,254)))


def visible_second_caret(frame):
    ink=writer_ink(frame)
    return ink['first']>60 and ink['second']>60 and ink['end_column']==17


def writer_history_line(frame):
    # The private fixture contains one exact line. Writer selects the
    # restored run on Redo. Its blue outline touches the last digit and
    # OCR interprets it as punctuation or a different number. Match the
    # whole region, including the blank area below and both caret phases.
    area=frame.crop((252,219,490,301))
    stamp=sha256(area.tobytes()).hexdigest()
    if stamp in (
        '4be401c421a90667ce526ba3d6515dc3b20960432930eda34ea0f5b2928be49b',
        '43b146cf765066f271aae2f91db66f5456d586895ef9914280860510c4da39be',
        '9cb645ba56770bba01f4d0499eb1f5f6c508e537bbf85192c51b3c189adfdd87'):
        return '12345'
    if stamp in (
        'e0eeafa6a1f2024c86899d2800ac3d958208b4c7eb21aad90cc10d118646afa1',
        '763295f22b582ad3b7af133faacc26b0493d3108226aace3c458a63785990d81'):
        return 'empty'
    return None


class History(docs['Documents'],docs['shapes']['Shapes']):
    def history_list(self,cmd,response,want,observe):
        selectors=runpy.run_path(str(Path(__file__).with_name('exercise-toolbar-choice251.py')))
        menu='Get'+cmd+'Strings'
        button=self.evidence.resolve(f'native/s{self.app}/standardbar/'+menu,'',response)
        case='history-list-'+cmd+'-'+response
        target=cmd+' Actions'
        def identify(frame,center):
            title=selectors['selector_title'](frame)
            if title!=target:
                raise ValueError(('wrong history window',target,title))
            return selectors['selector_bounds'](frame)
        before,frame,_=self.split_button('.uno:'+cmd,'.uno:'+menu,case,target,identify)
        result='blocked'
        actual='response not clicked'
        try:
            x,y=selectors['response_point'](frame,response,cmd)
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
            result='cancelled' if response=='Cancel' else 'effect'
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
        def read(before):
            for attempt in range(3):
                if attempt:
                    time.sleep(.45)
                frame=self.editor('writer-state-'+str(attempt))
                value=writer_history_line(frame)
                if value is not None:
                    return value
            raise ValueError('unrecognized Writer history line')
        if read(None)!='empty':
            raise ValueError('expected empty first line')
        self.type_keys('1 2 3 4 5')
        time.sleep(1)
        if read(None)!='12345':
            raise ValueError('typed digits missing')
        self.history('empty','12345',read)
        # Capture the selection collapse and Return inside the same
        # existing key delays. Keep all five subsequent keys together.
        for key,delay in [('ctrl-end',.2),('ret',1.5)]:
            self.send('sendkey '+key,0)
            start=time.monotonic()
            time.sleep(delay/2)
            self.shot('history-'+key)
            time.sleep(max(0,delay-(time.monotonic()-start)))
        self.type_keys('6 7 8 9 0')
        end=time.monotonic()
        lines=self.writer_lines('history-result',('12345 67890',))
        if lines!='12345 67890':
            # Keep the live failure. Without changing focus or forcing an
            # expose, distinguish a late paint from persistent missing ink.
            self.history_failure=ValueError(('history did not restore editable text',lines))
            with (self.folder/'history-paint.jsonl').open('x') as log:
                def sample(name,value):
                    print(json.dumps(dict(frame=name,seconds=time.monotonic()-end,
                                          lines=value)),file=log,flush=True)
                sample('history-result-blink2',lines)
                for delay in (5,10,20):
                    time.sleep(max(0,end+delay-time.monotonic()))
                    name='history-wait-'+str(delay)
                    frame=self.editor(name)
                    value=' '.join(docs['words'](frame,(252,219,490,301)).replace(' ','').split())
                    sample(name,value)
                    if value=='12345 67890':
                        break
        else:
            # OCR can read both lines when the cursor is in its off phase.
            # Sample passively before moving the pointer to Save. A partial
            # caret never counts, even if reopening later repairs the page.
            for sample_no in range(6):
                if sample_no:
                    time.sleep(.25)
                if visible_second_caret(self.editor('history-caret-'+str(sample_no))):
                    break
            else:
                self.history_failure=ValueError('full second-line caret not visible before Save')
        return 'two paragraphs'

    def close_file(self,name,*,timeout=70):
        # Keep the original passive and post-save captures. Only then
        # disturb the selection in the failed, private two-line fixture.
        if self.app=='writer' and name=='saved' and self.history_failure is not None:
            self.editor('history-post-save')
            for key in ('shift-home','ctrl-end','ctrl-home','ctrl-shift-end','right'):
                self.send('sendkey '+key,1)
                self.editor('history-probe-'+key)
        return super().close_file(name,timeout=timeout)

    def record_ink(self):
        # Preserve the full sequence even when save or reopen fails.
        from PIL import Image
        frames=['history-list-Redo-Redo-result','history-ctrl-end','history-ret',
                'history-result','history-result-blink1','history-result-blink2',
                *('history-caret-'+str(i) for i in range(6)),
                'history-wait-5','history-wait-10','history-wait-20',
                'save-before','history-post-save','history-probe-shift-home',
                'history-probe-ctrl-end','history-probe-ctrl-home',
                'history-probe-ctrl-shift-end','history-probe-right',
                'saved-before-close','reopen-ready','reopen-paint',
                'returned-before-close']
        with (self.folder/'history-ink.jsonl').open('x') as out:
            for name in frames:
                path=self.folder/(name+'.png')
                if path.is_file():
                    with Image.open(path) as frame:
                        print(json.dumps(dict(frame=name,**writer_ink(frame))),file=out)

    def run_document(self):
        # Complete the private save and reopen checks even after a stale
        # paint. They test the model independently and cannot erase it.
        self.history_failure=None
        try:
            try:
                super().run_document()
            finally:
                if getattr(self,'app',None)=='writer':
                    self.record_ink()
        except Exception as error:
            if self.history_failure is not None:
                raise self.history_failure from error
            raise
        if self.history_failure is not None:
            raise self.history_failure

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
    desk.enable_clip_trace()
    with desk.monitor:
        desk.icons=args.icons
        desk.edit_menu_clipboard=args.edit_menu
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.run_document()
