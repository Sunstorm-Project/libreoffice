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
import os
import subprocess
import sys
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
    # Ctrl+Home can leave the two-pixel caret immediately before the
    # first digit. Exclude only that column pair on this fixed SS2 page.
    # The two ODT archive checks still require the entire exact paragraph.
    caret = all(sum(frame.getpixel((x,y))[0] < 100 for y in range(242,267)) == 20
                for x in (176,177))
    left = 178 if caret else 166
    lines = docs['words'](frame, (left,234,475,302)).strip().splitlines()
    return (len(lines) >= 2 and lines[0].strip() == '12345'
            and 'Lorem ipsum' in lines[1])


def save_state(frame):
    status = docs['words'](frame, (5,878,169,898))
    if 'Saving document' in status:
        return 'saving'
    if re.search(r'\bPage\s+\d+\s+of\s+\d+', status):
        return 'page'
    return 'unknown'


receive = runpy.run_path(str(Path(__file__).with_name('visual-nav251.py')))['receive']


def counters(reply):
    line, = re.findall(rb'(?m)^hd: ([^\r\n]+)', reply)
    result = {}
    for key in ('rd_bytes','wr_bytes','rd_operations','wr_operations'):
        value, = re.findall(rb'\b'+key.encode()+rb'=(\d+)\b', line)
        result[key] = int(value)
    return result


class LargeWriter(docs['Documents']):
    def mark(self, phase):
        subprocess.run([sys.executable, '-IB', Path(__file__).with_name('mark-executed251.py'),
                        self.vm, phase], check=True)

    def disk_sample(self, stage):
        # These counters include the OS, code reads, paging and other
        # processes. Keep raw cumulative values for independent review.
        self.monitor.sendall(b'info blockstats\n')
        row = counters(receive(self.monitor))
        now = time.monotonic()
        if stage == 'before':
            self.origin = now
            self.baseline = row
        if any(row[k] < self.baseline[k] for k in row):
            raise ValueError('disk counters reset')
        if os.environ.get('SST251_SAVE_SAMPLE')=='1':
            with (self.vm/'serial.log').open('rb') as serial:
                serial.seek(self.offset)
                marks = re.findall(rb'(?m)^watch251 ([0-9]+)\r?$',serial.read())
            if not marks:
                raise ValueError('missing Writer process samples')
            row['watch'] = int(marks[-1])
        with (self.folder/'save-disk.jsonl').open('a') as stream:
            print(json.dumps(dict(stage=stage, seconds=now-self.origin, **row)), file=stream)
        if stage == 'page-visible':
            self.disk = {k:row[k]-self.baseline[k] for k in self.baseline}
            self.disk['seconds'] = now-self.origin

    def wait_until(self, step, visible, timeout):
        start = time.monotonic()
        while time.monotonic() - start < timeout:
            frame = self.shot(step)
            if not self.profile and step in ('saving','saved-page'):
                self.disk_sample(step)
            if visible(frame):
                self.times[step] = round(time.monotonic() - start, 2)
                print(step, self.times[step], flush=True)
                return
            time.sleep(.4)
        raise TimeoutError(step)

    def run_large(self, source):
        self.times = {}
        self.disk = None
        original = source.read_bytes()
        if sha256(original).hexdigest() != digest:
            raise ValueError('unexpected tdf120731 revision')
        expected = paragraphs(original)
        if len(expected) != 1105 or not expected[0].startswith('Lorem'):
            raise ValueError('unexpected fixture contents')
        launch = self.fixture_command(large=True)
        started = time.monotonic()
        if os.environ.get('SST251_SAVE_SAMPLE')=='1':
            # Preserve the dedicated diagnostic launch and sample only
            # the first open. Split commands at the Solaris tty limit.
            base = '/var/tmp/lg' + secrets.token_hex(4)
            target = base + '/sample.odt'
            self.shell('mkdir ' + base + ' && cp /mnt/tdf120731.odt ' + target +
                       ' && chmod 600 ' + target + ' &&', 'prepare')
            def launch(name, initial=False):
                sampler = ('env SST251_SAMPLE_1S=1 SST251_PHASE_MARKS=1 SST251_PARENT_VMSTAT=1 '
                           if initial else '')
                return (sampler + '/bin/ksh /mnt/office-run.sh reopen ' + target +
                        ' && uuencode ' + target + ' ' + name + ' >/dev/cua/a')
        self.open_file('initial', launch('saved', initial=True), timeout=600)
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
        if self.profile:
            self.mark('writer-save')
        else:
            self.disk_sample('before')
        self.send('sendkey ctrl-s', 0)
        self.wait_until('saving', lambda f: save_state(f) == 'saving', 60)
        self.wait_until('saved-page', lambda f: save_state(f) == 'page', 360)
        if self.profile:
            self.mark('writer-save-exit')
        else:
            self.disk_sample('page-visible')
            print('whole guest disk during save', self.disk, flush=True)
        saved = self.close_file('saved', timeout=240)
        if paragraphs(saved) != ['12345'] + expected:
            raise ValueError('new paragraph or original text changed')
        self.open_file('reopen', launch('returned'), timeout=600)
        self.send('sendkey ctrl-home')
        self.wait_until('reopened-text', inserted, 120)
        second = self.close_file('returned', timeout=240)
        if second != saved:
            raise ValueError('reopening changed document')
        result = dict(source=digest, saved=sha256(saved).hexdigest(), paragraphs=len(expected)+1,
                      observation_seconds=self.times, guest_disk=self.disk,
                      elapsed_seconds=round(time.monotonic()-started, 1))
        if self.profile:
            result = dict(source=digest, saved=sha256(saved).hexdigest(), paragraphs=len(expected)+1,
                          diagnostic='QEMU active-phase execution counts only')
        (self.folder/'large-writer.json').write_text(json.dumps(result)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vm', 'output', 'icons', 'source'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--execution-reference', type=Path)
    args = parser.parse_args()
    desk = LargeWriter(args.vm, 'writer', args.output, execution_reference=args.execution_reference)
    desk.profile = args.execution_reference is not None
    if desk.profile and (args.vm/'tags52').exists():
        raise ValueError('require a fresh execution profile')
    with desk.monitor:
        desk.icons = args.icons
        desk.run_large(args.source)
