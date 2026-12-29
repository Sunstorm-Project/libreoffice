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


def bound(path):
    header,*rows = path.read_text().splitlines()
    if not re.fullmatch(r'final_key_ns [1-9][0-9]* [a-f0-9]{64}', header) or len(rows) < 2:
        raise ValueError((path,'incomplete frame clock'))
    target = digest(path.with_suffix('.png'))
    start = last = int(header.split()[1])
    hits = []
    for row in rows:
        a,b,value = row.split()
        if not last <= int(a) <= int(b) or not re.fullmatch('[a-f0-9]{64}',value):
            raise ValueError((path,'invalid frame sample'))
        last = int(b)
        if value == target:
            hits.append(last-start)
    return hits[0]/1e9 if len(hits)>=2 and target != header.split()[2] else None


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


def report(vm):
    if not coverage(vm):
        raise ValueError((vm,'no frame clocks'))
    for path in paths(vm):
        elapsed = bound(path)
        print(path.stem, 'recurring settled frame (s)',
              'unconfirmed' if elapsed is None else f'{elapsed:.3f}')


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: frame_clock251.py CAPTURE')
    report(Path(sys.argv[1]))
