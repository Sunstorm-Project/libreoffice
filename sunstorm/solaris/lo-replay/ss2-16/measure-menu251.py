# SPDX-License-Identifier: MPL-2.0
"""Time two Alt+E cycles on a verified SS2 desktop. Host time includes capture."""
import importlib.util
from pathlib import Path
import re
import socket
import sys
import time
from PIL import Image

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('nav', here/'visual-nav251.py')
nav = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nav)


def region(frame):
    if frame.size != (1152, 900):
        raise ValueError('unexpected SS2 desktop')
    return frame.crop((57, 78, 284, 320)).convert('RGB')


def observe(vm, directory, phase):
    opening = phase in ('first', 'repeat')
    if not opening and phase not in ('first-close', 'repeat-close'):
        raise ValueError(phase)
    with Image.open(directory/'edit.png') as edited:
        doc = region(edited)
    target = vm/'menu-latency.ppm'
    with socket.socket(socket.AF_UNIX) as sock, (directory/(phase+'.tsv')).open('x') as log:
        sock.settimeout(15)
        sock.connect(str(vm/'monitor'))
        nav.receive(sock)

        def command(text):
            sock.sendall((text+'\n').encode('ascii'))
            return nav.receive(sock)

        def counters():
            line = re.search(rb'(?m)^hd: ([^\r\n]+)', command('info blockstats'))[1]
            return [int(re.search(rb'\b'+key+rb'=(\d+)', line)[1])
                    for key in (b'rd_bytes', b'wr_bytes')]

        def sample():
            target.unlink(missing_ok=True)
            command('screendump '+target.name)
            end = time.monotonic()
            with Image.open(target) as image:
                return end, image.convert('RGB')

        _, before = sample()
        initial = nav.distance(doc, region(before))
        if (opening and initial > 64) or (not opening and initial <= 5000):
            raise ValueError(('unexpected state before key', phase, initial))
        print('capture_s changed_pixels read_bytes write_bytes', file=log)
        baseline = counters()
        start = time.monotonic()
        command('sendkey '+('alt-e' if opening else 'esc'))
        previous = None
        while time.monotonic()-start < 180:
            tick = time.monotonic()
            end, frame = sample()
            area = region(frame)
            delta = nav.distance(doc, area)
            reads, writes = (v-b for v,b in zip(counters(), baseline))
            if min(reads, writes) < 0:
                raise ValueError('disk counters reset')
            print(f'{end-start:.4f}', delta, reads, writes, file=log, flush=True)
            matches = delta > 5000 if opening else delta <= 64
            if matches:
                if previous and (not opening or previous[0] == area.tobytes()):
                    # Reject transient frames by rechecking after a full second.
                    if end-previous[1] >= 1:
                        frame.save(directory/(phase+'.png'))
                        print(phase, 'observed_s read_B write_B', *previous[2:], flush=True)
                        target.unlink()
                        return
                else:
                    previous = (area.tobytes(), end, round(end-start, 4), reads, writes)
            else:
                previous = None
            time.sleep(max(0, tick+0.25-time.monotonic()))
    raise ValueError(('Edit did not settle', phase))


if __name__ == '__main__':
    observe(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
