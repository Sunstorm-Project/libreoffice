# SPDX-License-Identifier: MPL-2.0
"""Exercise Writer's local clipboard on a private SS2 document.

Start at a focused dtterm as for exercise-documents251. This checks the
toolbar and the document, not interchange with another X11 client.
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
        frame = self.editor(name)
        return ' '.join(docs['words'](frame, (252,219,490,301)).replace(' ','').split())

    def selection(self, case, top):
        # Verify the blue selection outline around both ends of the
        # intended five digits before clicking a clipboard command.
        frame = self.editor(case+'-selection')
        for y in (top, top+17):
            row = [frame.getpixel((x,y)) for x in range(252,300)]
            if sum(b-r>70 for r,g,b in row)<35:
                raise ValueError((case,'missing selection',y))

    def edit(self):
        expected = super().edit()
        for repeat in ('1', '2'):
            # Alternate the actual payload so a stale clipboard cannot
            # satisfy successive Paste checks. Keep the source selected
            # only through the click. Paste at a verified empty line.
            def paste(case, value):
                if self.lines(case+'-empty') != '12345':
                    raise ValueError('second paragraph was not cleared')
                self.exercise('standardbar', '.uno:Paste', case, '12345 '+value,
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
            self.exercise('standardbar', '.uno:Cut', 'cut'+repeat, '12345 67890', cut)
            self.keys('ctrl-home', 'shift-end')
            self.selection('copy'+repeat, 220)
            self.exercise('standardbar', '.uno:Copy', 'copy'+repeat, '12345 12345', copy)
            self.keys('ctrl-end', 'shift-home', *'67890')
            self.show_content(self.editor('restored'+repeat))
        return expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    desk = Clipboard(args.vm, 'writer', args.output)
    with desk.monitor:
        desk.evidence = docs['tools']['Evidence'](
            args.output, args.inventory, args.vm, desk.app, args.receipt)
        desk.icons = args.icons
        desk.run_document()
