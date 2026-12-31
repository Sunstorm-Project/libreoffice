# SPDX-License-Identifier: MPL-2.0
"""Exercise a private copy of upstream sw/qa/uitest/data/tdf120731.odt on the SS2.

Include that file at the root of a test-only UFS tree before sealing it.
Start with the read-only tree on /mnt and a focused test terminal.
"""
from hashlib import sha256
import argparse
import io
import json
import re
from pathlib import Path
import runpy
import secrets
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

docs = runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
digest = '07f5a7a712a44860db7b783c282c8e5cd519b75237530025aad46176235abd1e'


def paragraphs(data):
    with ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() or archive.read('mimetype') != b'application/vnd.oasis.opendocument.text':
            raise ValueError('invalid Writer document')
        root = ET.fromstring(archive.read('content.xml'))
    return [''.join(p.itertext()) for p in root.findall('office:body/office:text/text:p', docs['ns'])]


def inserted(frame):
    lines = docs['words'](frame, (166,234,475,302)).strip().splitlines()
    return (len(lines) >= 2 and lines[0].strip() == '12345'
            and 'Lorem ipsum' in lines[1])


def save_state(frame):
    status = docs['words'](frame, (5,878,169,898))
    if 'Saving document' in status:
        return 'saving'
    if re.search(r'\bPage\s+\d+\s+of\s+\d+', status):
        return 'page'
    return 'unknown'


class LargeWriter(docs['Documents']):
    def wait_until(self, step, visible, timeout):
        start = time.monotonic()
        while time.monotonic() - start < timeout:
            frame = self.shot(step)
            if visible(frame):
                self.times[step] = round(time.monotonic() - start, 2)
                print(step, self.times[step], flush=True)
                return
            time.sleep(.4)
        raise TimeoutError(step)

    def run_large(self, source):
        self.times = {}
        original = source.read_bytes()
        if sha256(original).hexdigest() != digest:
            raise ValueError('unexpected tdf120731 revision')
        expected = paragraphs(original)
        if len(expected) != 1105 or not expected[0].startswith('Lorem'):
            raise ValueError('unexpected fixture contents')
        base = '/var/tmp/lg' + secrets.token_hex(4)
        target = base + '/sample.odt'
        launch = '/bin/ksh /mnt/office-run.sh reopen ' + target + ' && uuencode ' + target + ' '
        prepare = 'mkdir ' + base + ' && cp /mnt/tdf120731.odt ' + target + ' && chmod 600 ' + target + ' && '
        started = time.monotonic()
        self.open_file('initial', prepare + launch + 'saved >/dev/cua/a', timeout=600)
        ready = time.monotonic()
        print('Writer toolbar visible after submission including command entry', round(ready-started, 1), flush=True)
        self.send('sendkey ctrl-end')
        self.wait_until('end', lambda f: 'Fusce pellentesque est orci' in
                        docs['words'](f,(165,618,593,660)), 120)
        self.send('sendkey ctrl-home')
        self.wait_until('start', lambda f: 'Lorem ipsum' in
                        docs['words'](f,(166,234,475,270)), 120)
        for key in '12345':
            self.send('sendkey ' + key, .5)
        self.send('sendkey ret', 0)
        self.shot('return')
        self.wait_until('edited', inserted, 120)
        self.send('sendkey ctrl-s', 0)
        self.wait_until('saving', lambda f: save_state(f) == 'saving', 60)
        self.wait_until('saved-page', lambda f: save_state(f) == 'page', 360)
        saved = self.close_file('saved', timeout=240)
        if paragraphs(saved) != ['12345'] + expected:
            raise ValueError('new paragraph or original text changed')
        self.open_file('reopen', launch + 'returned >/dev/cua/a', timeout=600)
        self.send('sendkey ctrl-home')
        self.wait_until('reopened-text', inserted, 120)
        second = self.close_file('returned', timeout=240)
        if second != saved:
            raise ValueError('reopening changed document')
        result = dict(source=digest, saved=sha256(saved).hexdigest(), paragraphs=len(expected)+1,
                      observation_seconds=self.times,
                      elapsed_seconds=round(time.monotonic()-started, 1))
        (self.folder/'large-writer.json').write_text(json.dumps(result)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vm', 'output', 'icons', 'source'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    desk = LargeWriter(args.vm, 'writer', args.output)
    with desk.monitor:
        desk.icons = args.icons
        desk.run_large(args.source)
