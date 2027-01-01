# SPDX-License-Identifier: MPL-2.0
"""Exercise real Motif buttons on a new disposable SS2 document."""
import argparse
import json
import io
import re
import subprocess
import csv
from hashlib import sha256
from pathlib import Path
import runpy
import time

here = Path(__file__).resolve().parent
desktop = runpy.run_path(str(here/'exercise-controls251.py'))
words = desktop['words']
locate = runpy.run_path(str(here/'live-toolbar251.py'))['locate']
Evidence = runpy.run_path(str(here/'control-results251.py'))['Evidence']


def locate_word(frame,label):
    buf=io.BytesIO()
    frame.resize((frame.width*2,frame.height*2)).save(buf,format='PNG')
    result=subprocess.run(['tesseract','stdin','stdout','--psm','11','tsv'],
                          input=buf.getvalue(),stdout=subprocess.PIPE,check=True)
    rows=csv.DictReader(result.stdout.decode().splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE)
    row,=[r for r in rows if r['text'].removesuffix(':')==label and float(r['conf'])>=75]
    return tuple((2*int(row[a])+int(row[b]))//4 for a,b in [('left','width'),('top','height')])


def caption_point(frame,rect,caption):
    """Require one complete CDE label including every word on the same line."""
    left,top,right,bottom=rect
    image=frame.crop(rect)
    buf=io.BytesIO()
    image.resize((image.width*3,image.height*3)).save(buf,format='PNG')
    result=subprocess.run(['tesseract','stdin','stdout','--psm','11','tsv'],
                          input=buf.getvalue(),stdout=subprocess.PIPE,check=True)
    lines={}
    for row in csv.DictReader(result.stdout.decode().splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE):
        if row['level']!='5':
            continue
        line=tuple(row[k] for k in ('block_num','par_num','line_num'))
        lines.setdefault(line,[]).append(row)
    hits=[]
    for rows in lines.values():
        text=' '.join(r['text'] for r in rows)
        if text not in (caption,caption+'...',caption+'…') or min(float(r['conf']) for r in rows)<75:
            continue
        first=rows[0]
        hits.append((left+(int(first['left'])+int(first['width'])//2)//3,
                     top+(int(first['top'])+int(first['height'])//2)//3))
    if len(hits)!=1:
        raise ValueError(('missing or ambiguous label',caption))
    return hits[0]


def character_page_bounds(frame):
    # A notebook remount sizes the shell for the current page. The Font
    # page and the Font Effects page do not share fixed coordinates.
    if frame.size!=(1152,900):
        return None
    active=(178,77,122)
    pixels=frame.load()
    edges=[x for x in range(1152) if pixels[x,450]==active]
    if not edges or not edges[0]<576<edges[-1] or edges[-1]-edges[0]<340:
        return None
    left,right=edges[0],edges[-1]
    ys=[y for y in range(900) if pixels[left,y]==pixels[right,y]==active]
    if not ys or not ys[0]<450<ys[-1]:
        return None
    top,bottom=ys[0],ys[-1]
    # Compare the full title, excluding the cursor and window controls.
    # The center stays fixed as CDE resizes the notebook around a page.
    mid=(left+right)//2
    title=frame.crop((mid-40,top+3,mid+61,top+21))
    if sha256(title.tobytes()).hexdigest()!='24f3a7451edfe76d2b2d41fb53f1b3292098d229d5277f2f938b98840375efb3':
        return None
    # Reset, OK, Cancel, Help in the installed Writer action area.
    x,y=left+227,bottom-19
    rect=(x-36,y-9,x+38,y+11)
    if sha256(frame.crop(rect).tobytes()).hexdigest()!='46f4ba4af49418a3751a3f14e75a2116be9dd5c997d47799f4089d722bedc25c':
        # On the final pre-click capture the pointer covers the label.
        if words(frame,rect).strip()!='Cancel':
            return None
    return left,top,right,bottom


def effects_tab(frame,bounds):
    # The two words can be merged with neighbouring tabs by OCR. The
    # fixed test palette provides an anchor in the Colibre underline.
    # Match the entire enabled label and its icon wherever the row wraps.
    left,top,right,bottom=bounds
    if bottom-top<300:
        raise ValueError('collapsed Character notebook')
    hits=[]
    data=frame.load()
    for y in range(top+43,min(top+122,bottom-4)):
        for x in range(left+4,right-116):
            if data[x,y]!=(255,73,85) or data[x-1,y]==data[x,y]:
                continue
            tile=frame.crop((x,y-20,x+116,y+5))
            if sha256(tile.tobytes()).hexdigest()=='03a41e8b9317bc600678d2f24da6766257885447fb53ec267c76cf8c524599de':
                hits.append((x+69,y-8))
    if len(hits)!=1:
        raise ValueError(('missing or ambiguous Font Effects tab',hits))
    return hits[0]


def character_cancel(frame):
    bounds=character_page_bounds(frame)
    if not bounds or bounds[3]-bounds[1]<300:
        return None
    return bounds[0]+227,bounds[3]-19


def character_label(frame,bounds,box,digest):
    # Rectangles are relative to the verified 742 Character page.
    # Motif distributes extra width across the three grid columns.
    # Match the complete caption, never the indicator or just a word.
    left,top,right,bottom=bounds
    x,y,r,b=box
    hits=[]
    for dy in range(top-111-6,top-111+7):
        for dx in range(left-318-3,left-318+33):
            if x+dx<=left or r+dx>=right or b+dy>=bottom-35:
                continue
            if sha256(frame.crop((x+dx,y+dy,r+dx,b+dy)).tobytes()).hexdigest()==digest:
                hits.append((dx,dy))
    if len(hits)!=1:
        raise ValueError(('missing or ambiguous Character caption',box))
    return hits[0]


def preview_paper(frame):
    # Locate the real recessed 124-row canvas. Require both bevels
    # and the complete lower edge above the action row. A scrollbar
    # with just a sliver of paper visible cannot meet these checks.
    bounds=character_page_bounds(frame)
    if not bounds:
        return None
    left,top,right,bottom=bounds
    x=left+14
    pixels=frame.load()
    white=(255,255,255)
    shadow=(93,96,105)
    light=(220,222,229)
    hits=[]
    for y in range(max(top+310,bottom-220),bottom-160):
        if not (pixels[x,y-2]==pixels[x,y-1]==shadow and pixels[x,y]==white
                and pixels[x,y+124]==pixels[x,y+125]==light):
            continue
        end=x
        while end<right-2 and pixels[end,y]==white:
            end+=1
        if end-x<489 or pixels[end,y]!=light or pixels[end+1,y]!=light:
            continue
        if any(pixels[i,j]!=white for i in (x+12,(x+end)//2,end-5) for j in (y+13,y+104)):
            continue
        if frame.crop((x,y+123,end,y+124)).getcolors()!=[(end-x,white)]:
            continue
        hits.append((x,y,end))
    return hits[0] if len(hits)==1 else None


def disabled_captions(frame):
    # Fixed 1152x900 CDE test desktop. Verify each caption independently.
    # The option gadget previously reset its pixmap to stippled black
    # even when the Position label and Individual words rendered correctly.
    captions=(
        ((338,592,420,610),'08d4c6bad80a4186b1cd89c23560e82b8531ba044e70ecbf8be80802d458161a'),
        ((461,592,539,610),'bfd15ba10f62750442ff68056903458dc1b013c5e4cb0b85ba9d8f2afaddb68b'),
        ((472,415,600,433),'1e8b5315991ca9e26df5b15328f5f501101f465318534763eb0d3f88ddfa4d01'),
    )
    bounds=character_page_bounds(frame)
    if not bounds:
        return False
    try:
        for box,expected in captions:
            character_label(frame,bounds,box,expected)
    except ValueError:
        return False
    return True


def character_preview(frame):
    # The SS2 Character / Font Effects preview used to paint only a
    # 114x55 corner. Require paper across the viewport and text in its
    # middle, so a cleared but undrawn canvas cannot satisfy this check.
    paper=preview_paper(frame)
    if not paper:
        return False
    x,top,end=paper
    center=(x+end)//2
    # A horizontal baseline alone can supply hundreds of dark pixels.
    # Require glyph strokes on several rows in both sample runs.
    for left,right in ((center-94,center-15),(center+7,center+95)):
        lines=sum(4<=sum(max(frame.getpixel((x,y)))<100 for x in range(left,right))
                  <right-left-4 for y in range(top+31,top+89))
        if lines<6:
            return False
    return True


# Enabled captions from the fixed 8-bit CDE Edit menu. Draw omits Repeat,
# and dynamic menu rows can shift the clipboard group vertically. Never
# click a greyed-out command or confuse Paste with Paste Special.
clipboard_labels={
    'Cut':'5b721965f9091855d157a1b377a10559fe5ff7e758992c14b111ad0e36ee1c81',
    'Copy':'795a80a363e4997aa959660eb6b54f9533893dd86680a3eaec8cfc8a277af3c3',
    'Paste':'063cd127baf1d40956867dfeff6196a6e4408b68cfa3b7931402a97b06bea444',
}


def edit_row(menu,cmd):
    if cmd=='SelectAll':
        # Include the whole underlined caption and its right margin.
        # Draw inserts Duplicate where the text editors have Repeat.
        ink=menu.crop((65,0,172,300)).convert('L').point(lambda p:255 if p==0 else 0)
        hits=[y for y in range(167,280)
              if sha256(ink.crop((0,y-10,107,y+10)).tobytes()).hexdigest()==
              'cbb7e80e6fc80e40cabb56bdcee28025ca9fbd9d544b516928ea39e2bf8cd8bb']
        if len(hits)!=1:
            raise ValueError(('missing or ambiguous Select All',hits))
        return hits[0]
    if cmd in clipboard_labels:
        hits=[]
        ink=menu.crop((65,0,136,205)).convert('L').point(lambda p:255 if p==0 else 0)
        for y in range(97,192):
            row=ink.crop((0,y-8,ink.width,y+9))
            box=row.getbbox()
            if box and box[1]==3 and box[3]==16 and sha256(row.crop(box).tobytes()).hexdigest()==clipboard_labels[cmd]:
                hits.append(y)
        if len(hits)!=1:
            raise ValueError(('missing or ambiguous enabled Edit row',cmd,hits))
        return hits[0]
    y={'Undo':64,'Redo':85}[cmd]
    # Dynamic labels have a colon and action suffix. Only the enabled row
    # has black text on this CDE color set.
    row=menu.crop((65,y-9,110,y+9)).convert('L').point(lambda x:255 if x>65 else 0)
    buf=io.BytesIO()
    row.resize((225,90)).save(buf,format='PNG')
    result=subprocess.run(['tesseract','stdin','stdout','--psm','7','tsv'],
                          input=buf.getvalue(),stdout=subprocess.PIPE,check=True)
    labels=csv.DictReader(result.stdout.decode().splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE)
    if [r['text'].removesuffix(':') for r in labels if float(r['conf'])>=75]!=[cmd]:
        raise ValueError('unverified Edit row '+cmd)
    return y


class Toolbar(desktop['Desktop']):
    def scan(self, name):
        # Park the cursor clear of both toolbars before pixel comparisons.
        self.position(157,217)
        frame = self.editor(name)
        rows = list(locate(frame,self.icons,self.app))
        (self.folder/(name+'.json')).write_text(json.dumps(rows,indent=2))
        return frame,rows

    def font_effects(self,case,expected,observe,*,switch_tab=True):
        # The Color tool owns the document color selector. Access the
        # Character notebook through the installed Writer menu occurrence.
        entry=self.evidence.resolve('modules/swriter/menubar/menubar.xml','.uno:FontDialog')
        if self.app!='writer' or entry['parents']!=['.uno:FormatMenu']:
            raise ValueError('wrong Character menu path')
        self.position(157,217)
        start=self.editor(case+'-start')
        if words(start,(5,29,700,52)).split()[:5]!=['File','Edit','View','Insert','Format']:
            raise ValueError('unexpected menu headings')
        result='blocked'
        actual='Character not opened'
        evidence=[]
        try:
            self.click(229,41,trace=case+'-heading')
            deadline=time.monotonic()+20
            while True:
                pane=self.shot(case+'-format')
                try:
                    x,y=caption_point(pane,(207,55,367,670),'Character')
                    break
                except ValueError:
                    if time.monotonic()>=deadline:
                        raise
                    time.sleep(.4)
            evidence.append(case+'-format.png')
            self.position(x,y)
            self.shot(case+'-character-target')
            self.send('mouse_button 1')
            self.send('mouse_button 0',1)
            # The menu command's final pointer position obscures part
            # of the label on some notebook sizes. Leave the dialog
            # unobscured before sampling the exact enabled caption.
            self.position(8,450)
            result='failed'
            deadline=time.monotonic()+40
            while True:
                frame=self.shot(case+'-character')
                bounds=character_page_bounds(frame)
                if bounds and bounds[3]-bounds[1]>=300:
                    break
                if time.monotonic()>=deadline:
                    if bounds:
                        raise ValueError(('Character page collapsed',bounds))
                    raise ValueError('focused Writer Character dialog missing')
                time.sleep(.5)
            evidence.append(case+'-character.png')
            if switch_tab:
                x,y=effects_tab(frame,bounds)
                self.position(x,y)
                self.send('mouse_button 1')
                self.send('mouse_button 0',1)
                self.position(157,217)
            actual=observe(start)
            if actual!=expected:
                raise ValueError((case,expected,actual))
            result='effect'
        except Exception as exc:
            actual=str(exc)
            raise
        finally:
            self.shot(case+'-result')
            self.evidence.record(entry,case,expected,actual,case+'-start.png',
                                 case+'-result.png',result,artifacts=evidence)

    def split_button(self, command, menu, case, expected, identify):
        # Locate the main icon in the current row, including after wrapping.
        # The 26px action, 2px gap and 15px arrow stay together.
        source=f'modules/s{self.app}/toolbar/standardbar.xml'
        entry=self.evidence.resolve(f'native/s{self.app}/standardbar/arrows',menu,'split')
        before,rows=self.scan(case+'-start')
        result,actual='blocked','arrow not activated'
        try:
            row,=[r for r in rows if r['source']==source and r['command']==command]
            (x,y),=row['centers']
            center=(x+22,y)
            self.click(*center,trace=case)
            result='failed'
            until=time.monotonic()+45
            while True:
                frame=self.shot(case+'-posted')
                try:
                    choice=identify(frame,center)
                    break
                except ValueError:
                    if time.monotonic()>=until:
                        raise
                    time.sleep(.5)
            result,actual='effect',expected
            return before,frame,choice
        except Exception as error:
            actual=str(error)
            raise
        finally:
            if result!='effect':
                self.shot(case+'-posted')
            self.evidence.record(entry,case+'-open',expected,actual,case+'-start.png',
                                 case+'-posted.png',result)

    def exercise(self, bar, command, case, expected, observe):
        source = f'modules/s{self.app}/toolbar/{bar}.xml'
        entry = self.evidence.resolve(source, command, 'native')
        before,rows = self.scan(case+'-before')
        outcome = 'blocked'
        observed = 'no activation'
        try:
            row, = [r for r in rows if r['source']==source and r['command']==command]
            center, = row['centers']
            self.click(*center,trace=case)
            outcome = 'failed'
            time.sleep(2)
            observed = observe(before)
            if observed!=expected:
                raise ValueError((case,expected,observed))
            outcome = 'effect'
            return observed
        except Exception as error:
            observed = str(error)
            raise
        finally:
            self.shot(case+'-after')
            attachments=[case+part for part in ('-target.png','-pressed.png','-menu.png')
                         if (self.folder/(case+part)).is_file()]
            self.evidence.record(entry,case,expected,observed,case+'-before.png',case+'-after.png',
                                 outcome,artifacts=attachments)

    def edit_menu(self, cmd, case, expected, observe):
        return self.choose_menu('.uno:EditMenu','.uno:'+cmd,case,expected,observe,
                                lambda frame:72,lambda frame:edit_row(frame,cmd))

    def choose_menu(self,parent,command,case,expected,observe,heading,row):
        self.position(157,217)
        entry=self.evidence.resolve(f'modules/s{self.app}/menubar/menubar.xml',command)
        if entry['parents']!=[parent]:
            raise ValueError('wrong menu parent')
        before=self.editor(case+'-before')
        outcome,observed='blocked','menu did not open'
        try:
            self.click(heading(before),41,trace=case)
            time.sleep(1)
            menu=self.shot(case+'-menu')
            y=row(menu)
            if not 52<=y<898:
                raise ValueError('menu row outside the active pane')
            remaining=y-41
            self.send(f'mouse_move 15 {min(60,remaining)}')
            while remaining>60:
                remaining-=60
                self.send(f'mouse_move 0 {min(60,remaining)}')
            outcome='failed'
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',2)
            observed=observe(before)
            if observed!=expected:
                raise ValueError((case,expected,observed))
            outcome='effect'
            return observed
        except Exception as error:
            observed=str(error)
            raise
        finally:
            self.shot(case+'-after')
            attachments=[case+part for part in ('-target.png','-pressed.png','-menu.png')
                         if (self.folder/(case+part)).is_file()]
            self.evidence.record(entry,case,expected,observed,case+'-before.png',case+'-after.png',
                                 outcome,artifacts=attachments)

    def clipboard_action(self,cmd,case,expected,observe):
        if cmd not in clipboard_labels:
            raise ValueError(cmd)
        if self.edit_menu_clipboard:
            return self.edit_menu(cmd,case,expected,observe)
        else:
            return self.exercise('standardbar','.uno:'+cmd,case,expected,observe)

    edit_menu_clipboard=False

    def history(self, undo, redo, observe, prefix=''):
        for control in ('toolbar','menu'):
            for run in (1,2):
                for cmd,want in [('Undo',undo),('Redo',redo)]:
                    case=prefix+control+cmd+str(run)
                    if control=='toolbar':
                        self.exercise('standardbar','.uno:'+cmd,case,want,observe)
                    else:
                        self.edit_menu(cmd,case,want,observe)

    def drag(self, x, y, dx, dy, release=(0,0)):
        self.position(x,y)
        try:
            self.send('mouse_button 1')
            # Send motion in bounded relative steps on the unaccelerated Sun mouse.
            steps = max(abs(dx),abs(dy))//40 + 1
            for i in range(steps):
                a = (i+1)*dx//steps-i*dx//steps
                b = (i+1)*dy//steps-i*dy//steps
                self.send(f'mouse_move {a} {b}')
            if release!=(0,0):
                self.send(f'mouse_move {release[0]} {release[1]}')
        finally:
            self.release_drag()

    def release_drag(self):
        self.send('mouse_button 0',1)

    def cell(self, name):
        frame = self.editor(name)
        return words(frame,(76,151,117,165)).strip().replace(' ','')

    def calc(self, route='drag'):
        # Hold document, commands, numeric values and verification constant.
        # Vary only which editor receives the first and second input.
        if route=='grid':
            self.editor('blank')
            for key in '12345':
                self.send('sendkey '+key)
            self.send('sendkey ret',2)
            if self.cell('committed')!='12345':
                raise ValueError('grid did not commit the initial value')
        else:
            super().calc()
        self.send('sendkey up',1)
        self.editor('reselect')
        if route=='drag':
            self.drag(132,119,-42,0,(-18,45))
        elif route not in ('grid','formula'):
            raise ValueError(route)
        for key in '987':
            self.send('sendkey '+key)
        self.send('sendkey ret',2)
        if self.cell('replaced')!='987':
            raise ValueError((route,'did not replace 12345 with 987'))
        self.history('12345','987',lambda before:self.cell('A1-check'),route+'-')

    def writer(self):
        # Check the reported failure before preparing a history fixture.
        for run in (1,2):
            case = 'character'+str(run)
            def dialog(before):
                for i in range(12):
                    shot = self.shot(case+'-dialog')
                    if character_cancel(shot) and character_preview(shot) and disabled_captions(shot):
                        return 'Character dialog with Cancel'
                    time.sleep(2)
                if not character_cancel(shot):
                    return 'missing Character dialog'
                if not character_preview(shot):
                    return 'clipped or absent font preview'
                return 'incorrect disabled captions'
            self.font_effects(case,'Character dialog with Cancel',dialog)
            entry = self.evidence.resolve('modules/swriter/ui/characterproperties.ui','','cancel')
            before = self.shot(case+'-cancel')
            outcome,observed = 'blocked','no Cancel'
            try:
                target=character_cancel(before)
                if not target:
                    raise ValueError('expected focused Character dialog with Cancel')
                self.position(*target)
                if character_cancel(self.shot(case+'-target-cancel'))!=target:
                    raise ValueError('Character dialog changed before click')
                outcome='failed'
                try:
                    self.send('mouse_button 1')
                finally:
                    self.send('mouse_button 0',2)
                closed=self.editor(case+'-closed')
                region=(260,226,860,740)
                if closed.crop(region).getextrema()!=((255,255),)*3:
                    raise ValueError('document area changed or dialog still present')
                observed='returned to empty page'
                outcome='cancelled'
            except Exception as error:
                observed=str(error)
                raise
            finally:
                self.shot(case+'-dismissed')
                self.evidence.record(entry,case,'returned to empty page',observed,
                                     case+'-cancel.png',case+'-dismissed.png',outcome)
        self.position(157,217)
        for key in '12345':
            self.send('sendkey '+key)
        time.sleep(2)
        def text(before):
            frame=self.editor('text-check')
            region=frame.crop((260,222,392,247))
            if region.getextrema()==((255,255),)*3:
                return 'empty'
            return words(frame,(252,220,400,252)).strip().replace(' ','') or 'unreadable'
        if text(None)!='12345':
            raise ValueError('expected typed Writer text')
        self.history('empty','12345',text)

    def draw(self):
        region = (570,380,680,456)
        def pixels(frame):
            return frame.crop(region).tobytes()
        original = pixels(self.editor('blank'))
        if original!=b'\xff'*len(original):
            raise ValueError('expected blank page interior')
        def rectangle(before):
            self.editor('selected-tool')
            self.drag(540,350,170,136)
            self.send('sendkey esc',1)
            self.position(157,217)
            result = self.editor('drawn')
            self.fill = pixels(result)
            if self.fill==original or self.fill!=self.fill[:3]*(len(original)//3):
                return 'missing or nonuniform rectangle fill'
            for x,y in [(515,408),(738,408),(600,325),(600,514)]:
                if result.getpixel((x,y))!=before.getpixel((x,y)):
                    return 'changed outside expected shape'
            return 'filled rectangle'
        self.exercise('toolbar','.uno:BasicShapes.rectangle','rectangle','filled rectangle',rectangle)
        def state(before):
            result = pixels(self.editor('shape-check'))
            return 'blank' if result==original else 'filled rectangle' if result==self.fill else 'other'
        self.history('blank','filled rectangle',state)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=('writer','calc','draw'))
    for key in ('output','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--calc-input',choices=('grid','formula','drag'))
    args=parser.parse_args()
    if args.calc_input and args.app!='calc':
        parser.error('--calc-input requires calc')
    desk=Toolbar(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=Evidence(args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        if args.calc_input:
            desk.calc(args.calc_input)
        else:
            getattr(desk,args.app)()
