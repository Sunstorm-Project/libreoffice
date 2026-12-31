# SPDX-License-Identifier: MPL-2.0
"""Distinguish delayed Writer display updates from missing input on a private document."""
import argparse
import json
from pathlib import Path
import runpy
import secrets
import time

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))


class ReturnTrial(docs['Documents']):
    def trial(self, scroll):
        base = '/var/tmp/rt' + secrets.token_hex(4)
        target = base + '/sample.odt'
        self.open_file('initial', 'mkdir ' + base + ' && cp /mnt/blank.odt ' + target +
                       ' && chmod 600 ' + target + ' && /bin/ksh /mnt/office-run.sh reopen ' +
                       target + ' && uuencode ' + target + ' saved >/dev/cua/a')
        for key in '12345':
            self.send('sendkey ' + key, .2)
        time.sleep(2)
        self.editor('first')
        if scroll:
            self.position(1138,333)
            for delta in (55,-55):
                try:
                    self.send('mouse_button 1')
                    for _ in range(4):
                        self.send('mouse_move 0 ' + str(delta), .45)
                finally:
                    self.send('mouse_button 0', 1)
                self.editor('drag' + str(delta))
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
        observations = [(round(stamp,3),docs['words'](frame,(252,219,490,301)).strip())
                        for stamp,frame in frames]
        (self.folder/'timing.json').write_text(json.dumps(dict(
            after_keys=end-start, observations=observations))+'\n')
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
    args = parser.parse_args()
    desk = ReturnTrial(args.vm,'writer',args.output)
    with desk.monitor:
        desk.icons = args.icons
        desk.trial(args.scroll)
