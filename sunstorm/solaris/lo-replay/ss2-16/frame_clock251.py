# SPDX-License-Identifier: MPL-2.0
"""Observe recurring settled SS2 frames after the final input event.

This is a visual upper bound in host time. It measures neither application
readiness nor durable writes. The ordinary settled-frame and saved-file
checks remain mandatory. Keep hashes and timing only, never a frame spool.
"""
from hashlib import sha256
from pathlib import Path
import re
import sys
import time

from PIL import Image


def digest(path):
    with Image.open(path) as frame:
        if frame.size != (1152,900):
            raise ValueError((path, 'unexpected SS2 display size'))
        return sha256(frame.convert('RGB').tobytes()).hexdigest()


def receive(sock):
    data = bytearray()
    while not data.endswith(b'(qemu) '):
        block = sock.recv(8192)
        if not block:
            raise EOFError('missing frame reply')
        data.extend(block)


def capture(sock, vm):
    tmp = Path(vm)/'clock251.ppm'
    tmp.unlink(missing_ok=True)
    begin = time.monotonic_ns()
    sock.sendall(b'screendump clock251.ppm\n')
    receive(sock)
    end = time.monotonic_ns()
    try:
        value = digest(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    return begin,end,value


def observe(sock,vm,path):
    begin,end,value = capture(sock,vm)
    with path.open('a') as stream:
        print(begin, end, value, file=stream)


def initial(sock, vm, path, start, delay, prior):
    with path.open('x') as stream:
        print('final_key_ns',start,prior,file=stream)
    sock.settimeout(12)
    stop = time.monotonic()+delay
    while time.monotonic() < stop:
        before = time.monotonic()
        observe(sock,vm,path)
        step = 0.5 if before-start/1e9 < 3 else 2
        time.sleep(max(0,min(stop,before+step)-time.monotonic()))


# Known full RGB hashes from indexed controls and 513/524/529b. Each
# pair differs only by a bitwise inverted two-pixel-wide insertion caret.
# Never ignore a region or learn new hashes from the run being timed.
caret_frames = {
    'writer-open': (
        'aa2730a7d9eb12c24f91fb1fa1a70c7d3add54416e93932a8d0c5eb1e69d724e',
        'bad7cf02bf5b740ce1d5d8cb3e45527dff1028b081836ecb089ded5f4d27c6cb'),
    'writer-edit': (
        '9e148fa4b75a69f686cff515ccaab09bdbb100f4d50268a2c07f77365d114bfd',
        '8b6c5489a027ba629e1b868ce559a1c98e7949110da5b3cd2215a9c8825f6803'),
    'writer-break': (
        '330426ca7f05d91d8a6a903754e9a506cba7f26664efa18aff29c1a9afbda7fe',
        '1e34878863a6fdd6df388bc1d5bb67c4ff095cbf1e1cb06e0c16a6d81d2f6ba3'),
    'writer-second': (
        'bf2f1dfba257843c250a7269b40236de1ba8faa4f36dc48fb7997488bc7fc67d',
        '49cc0020952773ef4589e6f477ee36c47926cd1fe24d795e732fd3efa2e73853'),
    'writer-reopen': (
        'c6cfaf062065de8d01105e7ef625cbf041c61b8590ad47b7b80831fc9f1fb027',
        '5b8a09c48e9f6d21c9757ee2e03bc1a72e70fb05a3c0d29709cce4a61b134411'),
    'draw-select': (
        '83311ca9ae9959254eea6766b82c67a9d270bc44aad11b3c2a56f105621de3cf',
        'e55f769d0e6b80540de99213f8ef608487d485f1c46ea1298a7aa6415dc7622f'),
}


def bound(path, *, caret=False, sustained=False):
    header,*rows = path.read_text().splitlines()
    if not re.fullmatch(r'final_key_ns [1-9][0-9]* [a-f0-9]{64}', header) or len(rows) < 2:
        raise ValueError((path,'incomplete frame clock'))
    target = digest(path.with_suffix('.png'))
    start = last = int(header.split()[1])
    pair = caret_frames.get(path.stem, ())
    accepted = pair if caret and target in pair else (target,)
    hits = {key: [] for key in accepted}
    # Supplement the original clock with the start of the final run of
    # matching samples. Require an exact hash to recur inside that run.
    first = None
    for row in rows:
        a,b,value = row.split()
        if not last <= int(a) <= int(b) or not re.fullmatch('[a-f0-9]{64}',value):
            raise ValueError((path,'invalid frame sample'))
        last = int(b)
        if value in hits:
            if first is None:
                first = last-start
            hits[value].append(last-start)
        elif sustained:
            first = None
            for times in hits.values():
                times.clear()
    if header.split()[2] in hits:
        return None
    if sustained:
        return first/1e9 if any(len(times)>=2 for times in hits.values()) else None
    return min((times[0]/1e9 for times in hits.values() if len(times)>=2), default=None)


def paths(vm):
    for app, folder, edit in (('calc','results','first formula'),
                              ('writer','warm-writer','edit break second'),
                              ('draw','warm-draw','select home')):
        for phase in ['open',*edit.split(),'save','reopen']:
            yield vm/folder/f'{app}-{phase}.clock'


def coverage(vm):
    clocks = set(vm.glob('*/*.clock'))
    if clocks and clocks != set(paths(vm)):
        raise ValueError((vm,'incomplete or unexpected response timings'))
    return bool(clocks)


def report(vm, *, caret=False, sustained=False):
    if not coverage(vm):
        raise ValueError((vm,'no frame clocks'))
    label = 'recurring frame with either caret (s)' if caret else 'recurring settled frame (s)'
    if sustained:
        label = 'start of sustained sampled match (s)'
    for path in paths(vm):
        elapsed = bound(path, caret=caret, sustained=sustained)
        print(path.stem, label,
              'unconfirmed' if elapsed is None else f'{elapsed:.3f}')


if __name__ == '__main__':
    sustained = sys.argv[1:2]==['--sustained']
    caret = sustained or sys.argv[1:2]==['--caret']
    if len(sys.argv)!=2+int(caret):
        raise SystemExit('usage: frame_clock251.py [--caret|--sustained] CAPTURE')
    report(Path(sys.argv[-1]),caret=caret,sustained=sustained)
