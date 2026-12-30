# SPDX-License-Identifier: MPL-2.0
"""Count UNO creation attempts and cached single-instance returns by guest sample interval."""
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import re
import runpy
import sys

providers = runpy.run_path(str(Path(__file__).with_name('provider-libraries251.py')))
kinds = ('plain', 'args', 'reuse', 'returned', 'empty')


def report(base):
    app, mode = base.name.split('-')
    if app not in providers['editors']:
        raise ValueError('unknown editor')
    _, samples, tags, points = providers['launch'](base,app)
    names = [tag.removeprefix(app+'-') for tag in tags]
    cuts = [i+1 for i,_ in points]
    names.append('exit')
    rows = {}
    seq = 0
    tick = 0
    closed = False
    attempts = Counter()
    for line in base.with_suffix('.log').read_bytes().split(b'\n'):
        if not line.startswith(b'uno251'):
            continue
        text = line.rstrip(b'\r').decode('ascii')
        if text == f'uno251 tick {tick+1}':
            tick += 1
            continue
        if closed:
            raise ValueError('activity after service disposal')
        if text == f'uno251 end {seq}' and seq:
            closed = True
            continue
        match = re.fullmatch(r'uno251 (\d+) ([a-z]+) ([a-zA-Z0-9_.:() -]{1,255})',text)
        if not match:
            raise ValueError('invalid or incomplete service stream')
        number, kind, implementation = match.groups()
        seq += 1
        if int(number)!=seq or seq>8192 or kind not in kinds:
            raise ValueError('invalid service sequence')
        if kind in ('plain','args','reuse'):
            attempts[implementation] += 1
        else:
            attempts[implementation] -= 1
            if attempts[implementation] < 0:
                raise ValueError('service result without a request')
        # A serial checkpoint can fall anywhere between its last
        # observed sample and the next tick. Leave that gap unattributed.
        phase = 'boundary' if tick in cuts else names[bisect_right(cuts,tick)]
        rows.setdefault((phase,implementation),Counter())[kind] += 1
    if not closed or tick!=len(samples):
        raise ValueError('missing or incomplete service trace')
    yield '\t'.join(('editor','launch','interval','implementation',*kinds))
    for (phase,impl),counts in rows.items():
        yield '\t'.join([app,mode,phase,impl,*(str(counts[k]) for k in kinds)])


if __name__=='__main__':
    print('\n'.join(report(Path(sys.argv[1]))))
