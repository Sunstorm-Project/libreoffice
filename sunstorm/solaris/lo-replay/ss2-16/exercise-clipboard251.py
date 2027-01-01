# SPDX-License-Identifier: MPL-2.0
"""Exercise Writer and Calc clipboard actions on private SS2 documents.

Start at a focused dtterm as for exercise-documents251. This checks the
toolbar or Edit menu and the document. It cannot prove X11 interchange.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import runpy
import time
from PIL import Image

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))


def original_paragraphs(frame):
    # The fixed 100% Writer fixture has a white gutter after both lines.
    # 758 and 779 agree byte-for-byte on the unselected digits. Only a
    # complete 2x17 caret may occupy the second-line insertion position.
    if frame.size!=(1152,900):
        return 'unexpected desktop size'
    area=frame.crop((256,220,490,301)).convert('RGB')
    if area.crop((38,0,40,17)).getcolors()!=[(34,(255,255,255))]:
        return 'stale pixels beside first paragraph'
    caret=(38,17,40,34)
    if area.crop(caret).getcolors()==[(34,(0,0,0))]:
        area.paste((255,255,255),caret)
    elif area.crop(caret).getcolors()!=[(34,(255,255,255))]:
        return 'partial second-line caret'
    if sha256(area.tobytes()).hexdigest()!='42db0d150521a56af0b7ddfd4597f45dc1c0556059d996ac16699be579679c6e':
        return 'changed paragraph pixels'
    return None


def cleared(frame):
    # A selected paragraph can disappear from OCR even when text remains.
    # Require a white background with only the exact two-pixel insertion
    # caret allowed in its on phase. Check the first line independently.
    # Text starts at x=256. The margin guide at x<=254 may be repainted.
    area=frame.crop((256,237,490,301)).convert('RGB')
    empty=Image.new('RGB',area.size,'white')
    if area.tobytes()!=empty.tobytes():
        empty.paste((0,0,0),(0,0,2,17))
        if area.tobytes()!=empty.tobytes():
            return False
    return docs['words'](frame,(252,219,490,237)).strip()=='12345'


def duplicate_matches(before,after):
    # Paste the first five digits onto the empty second line. The source
    # includes the margin guide at its upper left, outside the glyphs.
    if before.size!=after.size or after.size!=(1152,900) or not cleared(before):
        return False
    area=(252,219,490,237)
    if before.crop(area).tobytes()!=after.crop(area).tobytes():
        return False
    expected=Image.new('RGB',(234,64),'white')
    expected.paste(before.crop((257,220,294,237)),(1,0))
    actual=after.crop((256,237,490,301)).convert('RGB').tobytes()
    if actual==expected.tobytes():
        return True
    # Only the observed one-pixel insertion caret can differ.
    expected.paste((0,0,0),(38,0,39,17))
    return actual==expected.tobytes()


def calc_data_selected(frame):
    # SID_SELECTALL selects the current data area first when
    # SelectRangeBeforeAll is enabled. The only used block is A1:A2.
    if frame.size!=(1152,900):
        raise ValueError('wrong Calc selection geometry')
    return (all(frame.getpixel(p)==(0,0,0) for p in ((55,140),(10,158),(10,174))) and
            all(frame.getpixel(p)==(174,178,195) for p in ((130,140),(10,190))) and
            all(frame.getpixel((x,y))==(204,204,204) for x in (50,75) for y in (155,173)) and
            all(frame.getpixel(p)==(255,255,255) for p in ((50,186),(150,155),(150,173))))


def selection_state(app,frame):
    if frame.size!=(1152,900):
        raise ValueError('wrong selection geometry')
    if app=='writer':
        # A separate one-line selection cannot satisfy both outer edges.
        return all(sum(b-r>70 for r,g,b in frame.crop((255,y,300,y+1)).getdata())>=35
                   for y in (220,254))
    if app=='calc':
        # Require each far edge of the selected sheet, well outside the
        # used range. Test headers as well as the empty cell interiors.
        black=(0,0,0)
        cols=(128,374,702,1030)
        rows=(202,442,714,826)
        return (all(frame.getpixel((x,140))==black for x in cols) and
                all(frame.getpixel((10,y))==black for y in rows) and
                all(frame.getpixel((x,y))!=(255,255,255) for x in cols for y in rows))
    raise ValueError(app)


def formula_location(frame):
    # Keep the active cursor in A1 and clear the clipboard border first.
    # Copying the relative A2 formula would show 84 in A3, moving it 42.
    if docs['words'](frame,(78,151,117,165)).strip()!='21':
        raise ValueError('lost A1 during formula move')
    found=[]
    for row,y in enumerate((167,183),2):
        rect=(78,y,116,y+14)
        if frame.crop(rect).getcolors()==[(38*14,(255,255,255))]:
            continue
        if docs['words'](frame,rect).strip()!='42':
            raise ValueError(('unexpected formula result',row))
        found.append(row)
    if len(found)!=1:
        raise ValueError(('expected one formula',found))
    return '42 in A'+str(found[0])


class Clipboard(docs['Documents']):
    @staticmethod
    def verify_saved(app,data):
        expected=docs['verify'](app,data)
        if app=='calc':
            ns=docs['ns']
            with docs['ZipFile'](docs['io'].BytesIO(data)) as z:
                root=docs['ET'].fromstring(z.read('content.xml'))
            rows=root.findall('office:body/office:spreadsheet/table:table/table:table-row',ns)
            table='{'+ns['table']+'}'
            office='{'+ns['office']+'}'
            for index,row in enumerate(rows):
                if index<2 and row.get(table+'number-rows-repeated','1')!='1':
                    raise ValueError('unexpected repeated fixture row')
                for col,cell in enumerate(row.findall('table:table-cell',ns)):
                    if index<2 and col==0:
                        if cell.get(table+'number-columns-repeated','1')!='1':
                            raise ValueError('unexpected repeated fixture column')
                    elif (cell.get(table+'formula') or cell.get(office+'value-type')
                          or cell.get(office+'value') or ''.join(cell.itertext()).strip()):
                        raise ValueError('extra saved cell after move')
        return expected

    def all_content(self):
        if self.app=='calc':
            def data_area(before):
                if calc_data_selected(before) or selection_state('calc',before):
                    raise ValueError('data block already marked')
                self.position(157,217)
                deadline=time.monotonic()+10
                while True:
                    if calc_data_selected(self.editor('data-area-visible')):
                        return 'selected A1:A2'
                    if time.monotonic()>=deadline:
                        raise ValueError('first selection did not mark A1:A2')
                    time.sleep(.5)
            self.edit_menu('SelectAll','data-area','selected A1:A2',data_area)
        def selected(before):
            if self.app=='calc' and not calc_data_selected(before):
                raise ValueError('lost A1:A2 before full sheet selection')
            if selection_state(self.app,before):
                raise ValueError('selection already active')
            self.position(157,217)
            deadline=time.monotonic()+10
            while True:
                frame=self.editor('all-visible')
                if selection_state(self.app,frame):
                    return 'selected entire fixture'
                if time.monotonic()>=deadline:
                    raise ValueError('incomplete selection')
                time.sleep(.5)
        self.edit_menu('SelectAll','all','selected entire fixture',selected)
        self.keys('ctrl-end' if self.app=='writer' else 'ctrl-home')
        cleared=self.editor('all-cleared')
        if selection_state(self.app,cleared) or (self.app=='calc' and calc_data_selected(cleared)):
            raise ValueError('selection did not collapse')

    def move_formula(self):
        for source,target in ((2,3),(3,2)):
            case='move-A'+str(source)
            self.keys('ctrl-home',*(['down']*(source-1)))
            wanted='42 in A'+str(target)
            def paste(before):
                self.keys('ctrl-home',*(['down']*(target-1)))
                def moved(frame):
                    self.keys('ctrl-home')
                    self.position(157,217)
                    return formula_location(self.editor(case+'-result'))
                return self.clipboard_action('Paste',case+'-paste',wanted,moved)
            self.clipboard_action('Cut',case+'-cut',wanted,paste)

    def observe_source(self,case,row):
        pass

    def keys(self, *keys):
        for key in keys:
            self.send('sendkey ' + key, .35)
        time.sleep(1)

    live_clip=True

    def edit(self):
        try:
            return self.clipboard_edit()
        except Exception as failure:
            if getattr(self,'trace_clip',False):
                try:
                    with (self.vm/'serial.log').open('rb') as stream:
                        stream.seek(self.offset)
                        data=stream.read()
                    events=docs['clip_records'](data,self.clip_nonce,partial=True)
                    (self.folder/'caret-partial.json').write_text(json.dumps(events,indent=2)+'\n')
                except Exception as error:
                    failure.add_note('Partial caret trace unavailable: '+str(error))
            raise

    def lines(self, name):
        # Preserve strict text recognition and check the complete rendering
        # on the same frame. OCR alone can miss a partially inverted caret.
        for attempt in range(3):
            if attempt:
                time.sleep(.45)
            frame=self.editor(name+('' if not attempt else '-blink'+str(attempt)))
            problem=original_paragraphs(frame)
            if not problem:
                lines=' '.join(docs['words'](frame,(252,219,490,301)).replace(' ','').split())
                if lines=='12345 67890':
                    return lines
                problem='unexpected paragraph text '+repr(lines)
        raise ValueError((name,problem))

    def selection(self, case, top):
        # Verify the blue selection outline around both ends of the
        # intended five digits before clicking a clipboard command.
        frame = self.editor(case+'-selection')
        for y in (top, top+17):
            row = [frame.getpixel((x,y)) for x in range(252,300)]
            if sum(b-r>70 for r,g,b in row)<35:
                raise ValueError((case,'missing selection',y))

    def calc_clipboard(self):
        # Copy the plain number, then the formula. Its relative reference
        # must move to A2. A stale paste cannot satisfy both checks.
        for row,want in enumerate(('21','84')):
            case='copy'+str(row+1)
            self.keys('ctrl-home',*(['down']*row))

            def destination(name):
                # The Edit menu's Paste row puts the pointer over A2.
                # Move it out of the OCR area before inspecting the cells.
                self.position(157,217)
                frame=self.editor(case+'-'+name)
                try:
                    self.show_content(frame)
                except ValueError:
                    # Keep a failed display check failed. If A1 disappears
                    # after Undo and moving to A2, distinguish missing ink
                    # from a lost cell before discarding this private guest.
                    if row==1 and name=='blank':
                        for index in range(3):
                            time.sleep(1)
                            self.editor(case+'-passive-'+str(index))
                        self.send('sendkey ctrl-s',12)
                        data=self.close_file('saved')
                        result=docs['verify']('calc',data)
                        print('post-undo saved content:',result,flush=True)
                    raise
                # The A3 fill handle covers the last two corner pixels.
                area=(78,183,116,197)
                if frame.crop(area).getcolors()==[(38*14,(255,255,255))]:
                    return 'empty'
                return docs['words'](frame,area).strip()

            def copy(before):
                self.keys('ctrl-home','down','down')
                self.observe_source(case+'-copied',row)
                return self.clipboard_action('Paste',case+'-paste',want,
                                             lambda frame:destination('pasted'))

            if destination('blank')!='empty':
                raise ValueError('A3 must start empty')
            self.clipboard_action('Copy',case,want,copy)
            self.observe_source(case+'-pasted',row)
            # Capture the Copy effect with the verified paste still visible.
            # Undo can restore the exact original frame, including pointer.
            self.keys('ctrl-z','ctrl-home')
            self.observe_source(case+'-undone',row)
            if destination('undone')!='empty':
                raise ValueError('paste undo did not clear A3')

    def clipboard_edit(self):
        expected = super().edit()
        if self.app=='calc':
            self.calc_clipboard()
            self.move_formula()
            if self.edit_menu_clipboard:
                self.all_content()
            return expected
        for repeat in ('1', '2'):
            # Alternate the actual payload so a stale clipboard cannot
            # satisfy successive Paste checks. Keep the source selected
            # only through the click. Paste at a verified empty line.
            def paste(case, value):
                empty=self.editor(case+'-empty')
                if not cleared(empty):
                    raise ValueError('second paragraph was not cleared')
                def inserted(before):
                    if value!='12345':
                        return self.lines(case+'-inserted')
                    frame=self.editor(case+'-inserted')
                    return '12345 12345' if duplicate_matches(empty,frame) else 'duplicate mismatch'
                # The nested Paste already verified both lines. Propagate
                # that exact observation to Copy/Cut without a second OCR
                # pass on a different phase of the insertion caret.
                return self.clipboard_action('Paste', case, '12345 '+value,
                                             inserted)

            def cut(before):
                return paste('restore'+repeat, '67890')

            def copy(before):
                self.keys('ctrl-end')
                if self.lines('intact'+repeat) != '12345 67890':
                    raise ValueError('Copy changed the source')
                self.keys('shift-home', 'delete')
                return paste('duplicate'+repeat, '12345')

            self.keys('ctrl-end', 'shift-home')
            self.selection('cut'+repeat, 237)
            self.clipboard_action('Cut', 'cut'+repeat, '12345 67890', cut)
            self.keys('ctrl-home', 'shift-end')
            self.selection('copy'+repeat, 220)
            self.clipboard_action('Copy', 'copy'+repeat, '12345 12345', copy)
            self.keys('ctrl-end', 'shift-home', *'67890')
            if self.lines('restored'+repeat) != '12345 67890':
                raise ValueError('failed to restore original paragraphs')
        if self.edit_menu_clipboard:
            self.all_content()
        return expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--app',choices=('calc','writer'),default='writer')
    parser.add_argument('--edit-menu',action='store_true')
    args = parser.parse_args()
    desk = Clipboard(args.vm, args.app, args.output)
    desk.edit_menu_clipboard=args.edit_menu
    desk.enable_clip_trace()
    with desk.monitor:
        desk.evidence = docs['tools']['Evidence'](
            args.output, args.inventory, args.vm, desk.app, args.receipt)
        desk.icons = args.icons
        desk.run_document()
