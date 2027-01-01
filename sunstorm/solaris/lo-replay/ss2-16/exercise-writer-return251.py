# SPDX-License-Identifier: MPL-2.0
"""Distinguish delayed Writer display updates from missing input on a private document."""
import argparse
import json
from pathlib import Path
import runpy
import secrets
import time
from PIL import ImageChops

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))


class ReturnTrial(docs['Documents']):
    def scrollbar(self, before):
        # Anchor at the nearest edge. The Sun mouse reports relative motion,
        # and a long diagonal can lose packets during a document repaint.
        if before.size!=(1152,900):
            raise ValueError('unexpected Writer display geometry')
        # A newly started dtwm can leave the pointer at the center even
        # after the emulated controller receives the first relative moves.
        # Re-anchor unpressed motion only. Never repeat a click or drag.
        rect=(1131,326,1146,345)
        original=before.crop(rect)
        for attempt in range(3):
            for _ in range(18):
                self.send('mouse_move 75 -75', .12)
            self.send('mouse_move -13 0')
            for dy in (60,60,60,60,60,33):
                self.send('mouse_move 0 '+str(dy))
            deadline=time.monotonic()+4
            while True:
                frame=self.editor('scrollbar-target-'+str(attempt))
                diff=ImageChops.difference(original,frame.crop(rect))
                if sum(pixel!=(0,0,0) for pixel in diff.getdata())>=12:
                    frame.save(self.folder/'scrollbar-target.png')
                    return
                if time.monotonic()>=deadline:
                    break
                time.sleep(.25)
        raise ValueError('pointer arrival on Writer scrollbar not verified')

    def trial(self, scroll, park):
        base = '/var/tmp/rt' + secrets.token_hex(4)
        target = base + '/sample.odt'
        self.open_file('initial', 'mkdir ' + base + ' && cp /mnt/blank.odt ' + target +
                       ' && chmod 600 ' + target + ' && /bin/ksh /mnt/office-run.sh reopen ' +
                       target + ' && uuencode ' + target + ' saved >/dev/cua/a')
        for key in '12345':
            self.send('sendkey ' + key, .2)
        time.sleep(2)
        first = self.editor('first')
        region = (252,219,490,301)
        if '12345' not in docs['words'](first, region):
            raise ValueError('initial digits missing')
        if scroll:
            with self.input_trace('mouse'):
                self.scrollbar(first)
            for delta in (55,-55):
                try:
                    self.send('mouse_button 1')
                    for _ in range(4):
                        self.send('mouse_move 0 ' + str(delta), .45)
                finally:
                    self.send('mouse_button 0', 1)
                frame = self.editor('drag' + str(delta))
                if ('12345' in docs['words'](frame, region)) != (delta < 0):
                    raise ValueError('text did not move out of view and back')
        if park == 'bar' and not scroll:
            self.scrollbar(first)
        elif park == 'page':
            self.position(415,345)
        start = time.monotonic()
        self.send('sendkey ret', .1)
        self.shot('return')
        for key in '67890':
            self.send('sendkey ' + key, .2)
        end = time.monotonic()
        frames = []
        for delay in (0, .5, 1, 2, 4, 8, 15):
            time.sleep(max(0, end + delay - time.monotonic()))
            stamp = time.monotonic() - start
            frame = self.shot('delay' + str(delay))
            frames.append((stamp,frame))
        observations = [(round(stamp,3),docs['words'](frame,region).strip())
                        for stamp,frame in frames]
        (self.folder/'timing.json').write_text(json.dumps(dict(
            scroll=scroll, pointer=park, after_keys=end-start, observations=observations))+'\n')
        # Preserve the failed paint above. Send the save shortcut from a
        # fixed point so a misrouted keystroke cannot also mask the archive.
        self.position(157,217)
        self.editor('before-save')
        self.send('sendkey ctrl-s', 12)
        saved = self.close_file('saved')
        docs['verify']('writer',saved)
        self.show_content(frames[-1][1])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--scroll',action='store_true')
    parser.add_argument('--park',choices=['bar','page'])
    args = parser.parse_args()
    desk = ReturnTrial(args.vm,'writer',args.output)
    with desk.monitor:
        desk.icons = args.icons
        desk.trial(args.scroll,args.park or ('bar' if args.scroll else 'page'))
