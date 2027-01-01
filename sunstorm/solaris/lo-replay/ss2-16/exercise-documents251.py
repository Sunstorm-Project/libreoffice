# SPDX-License-Identifier: MPL-2.0
"""Save real edits to private ODF copies, check the archive, and reopen on the SS2.

Start with the read-only package mounted on /mnt and a focused dtterm.
Each test owns one newly created directory in the disposable guest.
"""
import argparse
import binascii
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

here=Path(__file__).resolve().parent
shapes=runpy.run_path(str(here/'exercise-shapes251.py'))
tools=shapes['tools']
shape=shapes['geometry']
words=tools['words']
exts={'writer':'odt','calc':'ods','draw':'odg'}
ns={name:'urn:oasis:names:tc:opendocument:xmlns:'+suffix+':1.0'
    for name,suffix in [('text','text'),('draw','drawing'),('table','table'),
                        ('style','style'),('office','office'),('fo','xsl-fo-compatible')]}


def calc_content(root,added):
    # A1 and A2 must be real cells on the original sheet. Flattening
    # rows from several sheets can mistake Sheet2.A1 for Sheet1.A2.
    table='{'+ns['table']+'}'
    office='{'+ns['office']+'}'
    sheets=root.findall('office:body/office:spreadsheet/table:table',ns)
    names=['Sheet1','Sheet2'] if added else ['Sheet1']
    if [sheet.get(table+'name') for sheet in sheets]!=names:
        raise ValueError(('unexpected Calc worksheets',names))
    rows=sheets[0].findall('table:table-row',ns)
    if len(rows)<2:
        raise ValueError('expected two original Calc rows')
    expected=set()
    for row,value,formula in zip(rows,('21','42'),(None,'of:=[.A1]*2')):
        cell=next((c for c in row if c.tag in (table+'table-cell',table+'covered-table-cell')),None)
        if (cell is None or cell.tag!=table+'table-cell' or
                row.get(table+'number-rows-repeated','1')!='1' or
                cell.get(table+'number-columns-repeated','1')!='1' or
                cell.get(office+'value-type')!='float' or cell.get(office+'value')!=value or
                cell.get(table+'formula')!=formula):
            raise ValueError(('unexpected Calc fixture cell',value,formula))
        expected.add(cell)
    for sheet in sheets:
        for cell in sheet.iter():
            if cell.tag not in (table+'table-cell',table+'covered-table-cell') or cell in expected:
                continue
            if (table+'formula' in cell.attrib or
                    any(k.startswith(office) and 'value' in k for k in cell.attrib) or
                    ''.join(cell.itertext()).strip()):
                raise ValueError(('extra Calc cell',sheet.get(table+'name')))
    return '21 and formula 42'


def verify(app,data,*,added=False):
    with ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() or len(archive.namelist())!=len(set(archive.namelist())):
            raise ValueError('corrupt or ambiguous ODF archive')
        mime={'writer':'text','calc':'spreadsheet','draw':'graphics'}[app]
        if archive.read('mimetype')!=('application/vnd.oasis.opendocument.'+mime).encode():
            raise ValueError('unexpected ODF type')
        root=ET.fromstring(archive.read('content.xml'))
    if app=='writer':
        paragraphs=root.findall('office:body/office:text/text:p',ns)
        if [''.join(p.itertext()) for p in paragraphs]!=['12345','67890']:
            raise ValueError('paragraph content changed')
        return 'two paragraphs'
    if app=='calc':
        return calc_content(root,added)
    pages=root.findall('office:body/office:drawing/draw:page',ns)
    if len(pages)!=1:
        raise ValueError('unexpected number of Draw pages')
    objects=pages[0].findall('draw:custom-shape',ns)
    if len(objects)!=1:
        raise ValueError('expected one custom shape')
    geometry=objects[0].find('draw:enhanced-geometry',ns)
    if geometry is None or geometry.get('{'+ns['draw']+'}type')!='rectangle':
        raise ValueError('expected a rectangle')
    return 'rectangle'


def clip_records(data,nonce,*,partial=False):
    if not re.fullmatch('[0-9a-f]{8}',nonce):
        raise ValueError('invalid clip nonce')
    lines=data.splitlines()
    start,=[i for i,line in enumerate(lines) if line==('clip-start-'+nonce).encode()]
    if partial:
        end=len(lines)
    else:
        end,=[i for i,line in enumerate(lines) if line==('clip-end-'+nonce).encode()]
    if not 1<=end-start-1<256:
        raise ValueError('empty or saturated caret trace')
    records=[]
    for index,line in enumerate(lines[start+1:end],1):
        if not re.fullmatch(rb'clip251 \d+ -?\d+ -?\d+ \d+ \d+ -?\d+ -?\d+ \d+ \d+(?: [0-9a-f]{8}){4}',line):
            raise ValueError('invalid caret record')
        seq,x,y,w,h,sw,sh,count,call=map(int,line.split()[1:-4])
        masks=[int(v,16) for v in line.split()[-4:]]
        if (seq!=index or not (1<=w<=4 and 1<=h<=32)
                or any(v>>h for v in masks) or any(masks[w:]) or (not count and any(masks))
                or (call!=1 if not records else call<=records[-1]['call'])):
            raise ValueError('inconsistent caret trace')
        records.append(dict(seq=seq,x=x,y=y,width=w,height=h,surface=[sw,sh],
                            rectangles=count,call=call,column_masks=masks[:w],first_column_mask=masks[0]))
    return records


def decode(data,name):
    lines=data.replace(b'\r',b'').split(b'\n')
    start,=[index for index,line in enumerate(lines)
            if re.fullmatch(b'begin [0-7]{3} '+re.escape(name.encode()),line)]
    end=lines.index(b'end',start+1)
    if lines[end-1] not in (b' ',b'`'):
        raise ValueError('missing uuencode terminator')
    return b''.join(binascii.a2b_uu(line) for line in lines[start+1:end-1])


def terminal(frame):
    if tools['desktop']['maximized'](frame):
        return False
    active=(178,77,122)
    # Only accept the active, unmaximized dtterm in the test desktop.
    for y in range(10,150):
        if (frame.getpixel((112,y-1))!=active and frame.getpixel((900,y))!=active and
            all(frame.getpixel((x,y+j))==active for x in (112,570) for j in range(16)) and
            words(frame,(115,y,570,y+17)).strip()=='Terminal'):
            return True
    return False


def grid_window(frame):
    # dtwm can draw the border over a still-visible terminal.
    # Sample the empty CDE client separately on this fixed palette.
    maximized=tools['desktop']['maximized'](frame)
    blank=maximized and all(frame.getpixel(p)==(174,178,195) for p in
                            ((210,220),(352,160),(543,327),(760,446),(432,432)))
    return maximized,blank


class Documents(shapes['CanvasToolbar']):
    verify_saved=staticmethod(verify)
    toolbar_keys=False
    grid_trace=False

    def grid_counters(self):
        return {}

    def first_grid(self):
        pass

    def observe_grid(self):
        # This is the fixed 8-bit SS2 A1/A2 fixture. Capture changes in the
        # two line directions separately from ink in the two numeric cells.
        # Observe without guest input. The ordinary OCR/ODF checks follow.
        gray=(204,204,204)
        start=time.monotonic()
        first=None
        last=None
        with (self.folder/'grid.jsonl').open('x') as out:
            while time.monotonic()-start<120:
                begin=time.monotonic()-start
                self.send('screendump screen.ppm',0)
                with tools['desktop']['Image'].open(self.vm/'screen.ppm') as image:
                    frame=image.convert('RGB')
                end=time.monotonic()-start
                counters=self.grid_counters()
                pixel=frame.load()
                rows=sum(pixel[153,y]==gray for y in range(165,806,16))
                def vertical(x):
                    return any(pixel[x,y]==gray for y in (237,477,769))
                others=sum(vertical(x) for x in range(118,1103,82) if x!=610)
                cols=others+vertical(610)
                ink=sum(pixel[x,y][0]<120 for x in range(79,117) for y in range(151,181))
                guide=sum(pixel[610,y]==(102,102,102) for y in range(152,815))
                maximized,blank=grid_window(frame)
                state=maximized,blank,rows,cols,ink,guide,others
                if state!=last:
                    frame.save(self.folder/f'grid-{begin:.3f}.png')
                    last=state
                print(json.dumps(dict(begin=begin,end=end,rows=rows,cols=cols,ink=ink,guide=guide,
                                      maximized=maximized,blank=blank,other_cols=others,
                                      **counters)),file=out,flush=True)
                if rows==41 and (cols==13 or (cols==12 and guide==317)) and ink==117 and first is None:
                    self.first_grid()
                    first=end
                if first is not None and end-first>6:
                    return
                time.sleep(.10)
        raise TimeoutError('no complete Calc grid in the fixed fixture')

    def park_on_control(self,command,*,split=False):
        case='split-key-route' if split else 'key-route'
        frame,rows=self.scan(case)
        row,=[r for r in rows if r['command']==command]
        (x,y),=row['centers']
        if split:
            entry=self.evidence.resolve(f'native/s{self.app}/standardbar/arrows','.uno:SaveAsMenu','split')
            if entry['parents']!=[command] or entry['kind']!='XmArrowButtonGadget':
                raise ValueError('expected a windowless Save split')
            x+=22  # Same adjacent 15px arrow as Toolbar.split_button.
        self.position(x,y)
        target=self.editor(case+'-target')
        rect=(x-8,y-8,x+8,y+8)
        if frame.crop(rect).tobytes()==target.crop(rect).tobytes():
            raise ValueError('pointer arrival over toolbar not verified')

    def writer_lines(self,name,expected=('12345','12345 67890','12345 12345')):
        # Sample both phases of the blinking caret. Keep the original
        # screenshots and accept only exact OCR, never strip punctuation.
        for attempt in range(3):
            if attempt:
                time.sleep(.45)
            frame=self.editor(name+('' if not attempt else '-blink'+str(attempt)))
            lines=words(frame,(252,219,490,301)).replace(' ','').split()
            if ' '.join(lines) in expected:
                break
        return ' '.join(lines)

    def before_submit(self,step):
        pass

    def shell(self,command,step):
        if len(command.encode('ascii'))>=256:
            raise ValueError('command exceeds Solaris terminal input limit')
        # The serial uuencode terminator can precede dtwm repainting
        # the terminal title. Wait without input and retain both frames.
        deadline=time.monotonic()+15
        name=step+'-focus'
        while not terminal(self.shot(name)):
            if time.monotonic()>=deadline:
                raise ValueError('expected focused test terminal')
            time.sleep(.5)
            name=step+'-focus-wait'
        keys={'=':'equal','_':'shift-minus',' ':'spc','/':'slash','.':'dot','-':'minus','>':'shift-dot','&':'shift-7','*':'shift-8',
              '$':'shift-4','?':'shift-slash'}
        keys.update({"'":'apostrophe','"':'shift-apostrophe',':':'shift-semicolon',
                     '<':'shift-comma','|':'shift-backslash'})
        for char in command:
            self.send('sendkey '+keys.get(char,'shift-'+char.lower() if char.isupper() else char)+' 45',.115)
        self.before_submit(step)
        self.send('sendkey ret',1)

    def open_file(self,step,command,*,timeout=120,untitled=False):
        self.offset=(self.vm/'serial.log').stat().st_size
        self.shell(command,step)
        if command.startswith('/bin/ksh /mnt/session251.sh '):
            marker=('opening'+command.split()[-1]).encode()
            deadline=time.monotonic()+30
            with (self.vm/'serial.log').open('rb') as stream:
                stream.seek(self.offset)
                pending=b''
                while True:
                    pending+=stream.read()
                    lines=pending.split(b'\n')
                    pending=lines.pop()
                    replies=[line.rstrip(b'\r') for line in lines]
                    failure=next((line for line in replies if line.startswith(b'document-failed ')),None)
                    if failure:
                        self.shot(step+'-command-error')
                        raise RuntimeError((step,failure))
                    if marker in replies:
                        break
                    if time.monotonic()>=deadline:
                        self.shot(step+'-submission-timeout')
                        raise TimeoutError(step+' fixture did not acknowledge launch')
                    time.sleep(.2)
        self.position(157,217)
        if self.grid_trace and step=='reopen':
            self.observe_grid()
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            frame=self.shot(step+'-opening')
            if tools['desktop']['maximized'](frame):
                title=words(frame,(300,3,855,25)).lower()
                expected='untitled 1' if untitled else 'sample'
                if self.app in title and expected in title:
                    if all(r['centers'] for r in tools['locate'](frame,self.icons,self.app)):
                        return self.editor(step+'-ready')
            time.sleep(2)
        raise TimeoutError(step)

    def close_file(self,name,*,timeout=70):
        # dtwm gives focus to the window under the pointer on close.
        # A right-hand toolbar command can leave it over File Manager.
        # Park over the test terminal's client area before Alt+F4.
        self.position(157,217)
        self.editor(name+'-before-close')
        self.send('sendkey alt-f4',2)
        return self.wait_return(name,timeout=timeout)

    def wait_return(self,name,*,timeout=70):
        deadline=time.monotonic()+timeout
        self.shot(name+'-after-close-request')
        data=b''
        while time.monotonic()<deadline:
            with (self.vm/'serial.log').open('rb') as stream:
                stream.seek(self.offset)
                data=stream.read()
            error=re.search(rb'(?m)^document-failed ([0-9]+)\r?$',data)
            if error:
                self.shot(name+'-command-error')
                raise RuntimeError(f'{name} launcher or archive command exited {int(error[1])}')
            if b'\nend\n' in data.replace(b'\r',b''):
                if name=='saved' and getattr(self,'trace_clip',False):
                    self.clip_capture=data
                result=decode(data,name)
                (self.folder/(name+'.'+exts[self.app])).write_bytes(result)
                return result
            time.sleep(1)
        self.shot(name+'-close-timeout')
        raise TimeoutError(f'{name} close timed out with {len(data)} serial bytes')

    def show_content(self,frame):
        if self.app=='writer':
            lines=words(frame,(252,219,490,301)).replace(' ','').split()
            if lines!=['12345','67890']:
                raise ValueError(('unexpected Writer rendering',lines))
            return 'two paragraphs'
        if self.app=='calc':
            cells=[words(frame,(78,y,117,y+14)).strip() for y in (151,167)]
            if cells!=['21','42']:
                raise ValueError(('unexpected Calc rendering',cells))
            return '21 and formula 42'
        return shape(frame,'rectangle')

    def edit(self):
        if self.app=='draw':
            def rectangle(before):
                self.editor('tool-selected')
                self.drag(540,350,170,136)
                self.send('sendkey esc',1)
                self.position(157,217)
                if self.toolbar_keys:
                    self.await_shape('before-history','rectangle')
                    self.park_on_control('.uno:BasicShapes.rectangle')
                    for cycle in (1,2,3):
                        if cycle==3:
                            self.park_on_control('.uno:Save',split=True)
                        self.send('sendkey ctrl-z',2)
                        self.await_shape('key-undo'+str(cycle),'empty')
                        self.send('sendkey ctrl-y',2)
                        self.await_shape('key-redo'+str(cycle),'rectangle')
                return self.await_shape('inserted','rectangle')
            self.exercise('toolbar','.uno:BasicShapes.rectangle','draw-insert','rectangle',rectangle)
        else:
            if self.toolbar_keys:
                self.park_on_control('.uno:Save')
            keys=('1 2 3 4 5 ret 6 7 8 9 0' if self.app=='writer' else
                  '2 1 ret equal shift-a 1 shift-8 2 ret')
            for pos,key in enumerate(keys.split()):
                # Keep direct typing coverage over the main button, then
                # require Return and the next row with the pointer over
                # the arrow. Archive checks prove both halves arrived.
                if self.toolbar_keys and pos==(5 if self.app=='writer' else 2):
                    self.park_on_control('.uno:Save',split=True)
                self.send('sendkey '+key,1.5 if key=='ret' else .2)
            time.sleep(2)
        if self.app=='writer':
            lines=self.writer_lines('edited',('12345 67890',))
            if lines!='12345 67890':
                raise ValueError(('unexpected Writer rendering',lines))
            return 'two paragraphs'
        return self.show_content(self.editor('edited'))

    def enable_clip_trace(self):
        self.trace_clip=self.app=='writer' and os.environ.get('SST251_HISTORY_PROBE')=='1'
        if self.trace_clip and not self.private_fixture():
            raise ValueError('clip trace requires private session media')

    def private_fixture(self):
        return ('SST251_PRIVATE_MEDIA' in os.environ and
                os.environ['SST251_PRIVATE_MEDIA']==str(self.vm))

    def fixture_command(self,*,large=False):
        ext=exts[self.app]
        if large and self.app!='writer':
            raise ValueError('tdf120731 requires Writer')
        source='tdf120731.odt' if large else 'blank.'+ext
        if self.private_fixture():
            token=secrets.token_hex(4)
            def guest_command(name,initial=False):
                if name not in ('saved','prepared','returned','discard','save'):
                    raise ValueError('unexpected returned archive name')
                mode=('large' if large else 'new') if initial else 'again'
                nonce=secrets.token_hex(4)
                if initial and getattr(self,'trace_clip',False):
                    if mode!='new' or name!='saved' or ext!='odt':
                        raise ValueError('unexpected clip fixture')
                    mode='cliplive' if getattr(self,'live_clip',False) else 'clip'
                    self.clip_nonce=nonce
                return f'/bin/ksh /mnt/session251.sh {mode} {token} {ext} {name} {nonce}'
            return guest_command
        base='/var/tmp/ss'+secrets.token_hex(4)
        def command(name,initial=False):
            # Avoid repeating the full pathname four times in a 256-byte tty.
            prefix='p='+base+'/sample.'+ext+' && '
            if initial:
                prefix+='mkdir '+base+' && cp /mnt/'+source+' $p && chmod 600 $p && '
            return (prefix+'/bin/ksh /mnt/office-run.sh reopen $p && uuencode $p '+
                    name+' >/dev/cua/a || echo document-failed $? >/dev/cua/a')
        return command

    def wait_content(self,frame,expected):
        # The shell and toolbar can map before the cell grid, text or
        # drawing has painted. Require the same contents without sending
        # input or forcing a repaint. Preserve the initial and last frames.
        deadline=time.monotonic()+20
        while True:
            try:
                if self.show_content(frame)!=expected:
                    raise ValueError('unexpected reopened document')
                break
            except ValueError:
                if time.monotonic()>=deadline:
                    raise
            time.sleep(1)
            frame=self.editor('reopen-paint')

    def run_document(self):
        launch=self.fixture_command()
        self.open_file('initial',launch('saved',initial=True))
        expected=self.edit()
        def save(before):
            time.sleep(9)
            self.saved=self.close_file('saved')
            return self.verify_saved(self.app,self.saved)
        self.exercise('standardbar','.uno:Save','save',expected,save)
        frame=self.open_file('reopen',launch('returned'))
        self.wait_content(frame,expected)
        second=self.close_file('returned')
        if second!=self.saved or self.verify_saved(self.app,second)!=expected:
            raise ValueError('close after reopen modified the saved document')
        if getattr(self,'trace_clip',False):
            records=clip_records(self.clip_capture,self.clip_nonce)
            (self.folder/'caret-clip.json').write_text(json.dumps(records,indent=2)+'\n')
            del self.clip_capture
        (self.folder/'roundtrip.json').write_text(json.dumps(dict(app=self.app,content=expected,
            package=self.evidence.package,sha256=sha256(second).hexdigest()))+'\n')
        if self.grid_trace:
            check_grid(self.folder)


def check_grid(folder):
    # Keep the document result distinct from the repaint verdict.
    samples=[json.loads(line) for line in (folder/'grid.jsonl').read_text().splitlines()]
    first=next(i for i,r in enumerate(samples) if r['rows']==41 and r['ink']==117 and r['cols']>=12)
    observed=samples[first:]
    if not observed or observed[-1]['end']-observed[0]['end']<5:
        raise ValueError('incomplete observation after numeric cells appeared')
    lost=[r for r in observed if r['rows']!=41 or r['ink']!=117 or r['cols']<12]
    if lost:
        raise ValueError(('unrelated cells cleared during repaint',lost[0]))
    if any(r['other_cols']!=12 for r in observed):
        raise ValueError('expected all twelve non-guide columns throughout repaint')
    if any(r['guide']!=317 or r['cols']!=12 for r in observed[-3:]):
        raise ValueError('expected dashed page break in the final grid')
    print('page break visible, numeric cells and horizontal grid stable',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=exts)
    parser.add_argument('--toolbar-keys',action='store_true')
    parser.add_argument('--grid-trace',action='store_true')
    for key in ('output','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    desk=Documents(args.vm,args.app,args.output)
    desk.enable_clip_trace()
    desk.toolbar_keys=args.toolbar_keys
    if args.grid_trace and args.app!='calc':
        parser.error('--grid-trace requires calc')
    desk.grid_trace=args.grid_trace
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.run_document()
