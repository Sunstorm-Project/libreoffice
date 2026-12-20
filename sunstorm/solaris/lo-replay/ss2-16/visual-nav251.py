"""Measure SS2 Page Down and return using prior validated suite frames.

A visual match is an observation, not a guarantee of input readiness.
Retain the normal settled screenshots and content checks independently.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import socket
import time
from PIL import Image, ImageChops

folders = {'calc': 'results', 'writer': 'warm-writer', 'draw': 'warm-draw'}


def viewport(path):
    with Image.open(path) as image:
        if image.size != (1152,900):
            raise ValueError('unexpected framebuffer size')
        return image.crop((8,130,1135,878)).convert('RGB')


def distance(a, b):
    delta = ImageChops.difference(a, b)
    r,g,blue = delta.split()
    return a.width*a.height - ImageChops.lighter(r, ImageChops.lighter(g,blue)).histogram()[0]


def receive(sock):
    data = bytearray()
    while not data.endswith(b'(qemu) '):
        packet = sock.recv(65536)
        if not packet:
            raise EOFError('monitor disconnected')
        data.extend(packet)
    return bytes(data)


def measure(vm, app, phase, reference, output):
    folder = reference/folders[app]
    target = viewport(folder/f'{app}-{phase}.png')
    key = 'pgdn' if phase=='down' else ('pgup' if app=='draw' else 'ctrl-home')
    with socket.socket(socket.AF_UNIX) as sock, output.open('x') as stream, \
            output.with_suffix('.frames').open('x') as frames:
        sock.settimeout(15)
        sock.connect(str(vm/'monitor'))
        receive(sock)

        def command(text):
            sock.sendall((text+'\n').encode('ascii'))
            return receive(sock)

        def capture():
            path = vm/'latency.ppm'
            path.unlink(missing_ok=True)
            command('screendump latency.ppm')
            end = time.monotonic()
            return end, viewport(path)

        def reads():
            reply = command('info blockstats')
            return int(re.search(rb'(?m)^hd: [^\r\n]*\brd_bytes=(\d+)', reply)[1])

        _, before = capture()
        separation = distance(before,target)
        if separation < 1000:
            raise ValueError('target too similar to starting frame')
        print('start_s end_s changed_pixels remaining_pixels guest_read_bytes', file=stream)
        baseline = reads()
        start = time.monotonic()
        command('sendkey '+key)
        consecutive = 0
        while time.monotonic()-start < 90:
            begin = time.monotonic()
            end, frame = capture()
            remaining = distance(frame,target)
            print(f'{begin-start:.4f}', f'{end-start:.4f}', distance(frame,before), remaining,
                  reads()-baseline, file=stream, flush=True)
            print(sha256(frame.tobytes()).hexdigest(), file=frames, flush=True)
            # Allow a blinking 2x16 caret and a few grid border pixels.
            consecutive = consecutive+1 if remaining <= 64 else 0
            if consecutive >= 2 and end-start >= 2.5:
                break
            time.sleep(max(0,begin+0.5-time.monotonic()))
        (vm/'latency.ppm').unlink(missing_ok=True)


def report(path):
    rows = path.read_text().splitlines()
    if not rows or rows[0] != 'start_s end_s changed_pixels remaining_pixels guest_read_bytes':
        raise ValueError(path)
    last = 0
    first = None
    hits = 0
    previous_bytes = 0
    for line in rows[1:]:
        a,b,c,d,e = line.split()
        begin,end = float(a),float(b)
        changed,remaining,volume = int(c),int(d),int(e)
        if not last <= begin <= end or min(changed,remaining)<0 or volume<previous_bytes:
            raise ValueError(line)
        if remaining<=64 and changed>=936:
            if not hits:
                first = (last, end, volume)
            hits += 1
        else:
            hits = 0
        last,previous_bytes = begin,volume
    return first if hits >= 2 else None


def observed(path, settled):
    """First exact observation of a recurring final viewport, including caret."""
    report(path)  # Validate the independent historical comparison.
    rows = path.read_text().splitlines()[1:]
    hashes = path.with_suffix('.frames').read_text().splitlines()
    if len(rows) != len(hashes) or any(not re.fullmatch('[0-9a-f]{64}', h) for h in hashes):
        raise ValueError('missing or invalid frame hashes')
    target = sha256(viewport(settled).tobytes()).hexdigest()
    matches = []
    for row, digest in zip(rows, hashes):
        _, end, changed, _, volume = row.split()
        if digest == target and int(changed) >= 1000:
            matches.append((float(end), int(volume)))
    return matches[0] if len(matches) >= 2 else None


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--settled', type=Path)
    parser.add_argument('--capture', nargs=4, metavar=('VM','APP','PHASE','REFERENCE'))
    args = parser.parse_args()
    if args.capture:
        vm,app,phase,reference = args.capture
        if phase not in ('down','back') or app not in folders:
            parser.error('unknown navigation phase')
        measure(Path(vm),app,phase,Path(reference),args.output)
    print(args.output.name, 'observation window in seconds and read bytes', report(args.output))
    if args.settled:
        print(args.output.name, 'first recurring exact final frame in seconds and read bytes',
              observed(args.output, args.settled))
