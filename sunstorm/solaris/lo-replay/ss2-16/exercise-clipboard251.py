# SPDX-License-Identifier: MPL-2.0
"""Exercise Writer and Calc clipboard actions on private SS2 documents.

Start at a focused dtterm as for exercise-documents251. This checks the
toolbar or Edit menu and the document. It cannot prove X11 interchange.
"""
import argparse
from pathlib import Path
import runpy
import time

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))


class Clipboard(docs['Documents']):
    def keys(self, *keys):
        for key in keys:
            self.send('sendkey ' + key, .35)
        time.sleep(1)

    def lines(self, name):
        return self.writer_lines(name)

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
                frame=self.editor(case+'-'+name)
                self.show_content(frame)
                # The A3 fill handle covers the last two corner pixels.
                area=(78,183,116,197)
                if frame.crop(area).getcolors()==[(38*14,(255,255,255))]:
                    return 'empty'
                return docs['words'](frame,area).strip()

            def copy(before):
                self.keys('ctrl-home','down','down')
                self.clipboard_action('Paste',case+'-paste',want,
                                      lambda frame:destination('pasted'))
                self.keys('ctrl-z')
                if destination('undone')!='empty':
                    raise ValueError('paste undo did not clear A3')
                return want

            if destination('blank')!='empty':
                raise ValueError('A3 must start empty')
            self.clipboard_action('Copy',case,want,copy)

    def edit(self):
        expected = super().edit()
        if self.app=='calc':
            self.calc_clipboard()
            return expected
        for repeat in ('1', '2'):
            # Alternate the actual payload so a stale clipboard cannot
            # satisfy successive Paste checks. Keep the source selected
            # only through the click. Paste at a verified empty line.
            def paste(case, value):
                if self.lines(case+'-empty') != '12345':
                    raise ValueError('second paragraph was not cleared')
                self.clipboard_action('Paste', case, '12345 '+value,
                              lambda before: self.lines(case+'-inserted'))
                return self.lines(case+'-result')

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
    with desk.monitor:
        desk.evidence = docs['tools']['Evidence'](
            args.output, args.inventory, args.vm, desk.app, args.receipt)
        desk.icons = args.icons
        desk.run_document()
