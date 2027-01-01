# SPDX-License-Identifier: MPL-2.0
"""Replay the 711 crash inputs in a disposable maximized 8-bit SS2 editor.

Requires a fresh blank document and xset m 1 1 in the test desktop.
Leave the window and captures available for inspection on failure.
"""
from pathlib import Path
from hashlib import sha256
from contextlib import contextmanager
import argparse
import os
import re
import runpy
import socket
import subprocess
import time
from PIL import Image, ImageChops

here = Path(__file__).resolve().parent
maximized = runpy.run_path(str(here/'check-cells251.py'))['maximized']


def words(frame, rect):
    import io
    buf = io.BytesIO()
    crop = frame.crop(rect)
    crop.resize((crop.width*3, crop.height*3)).save(buf, format='PNG')
    return subprocess.run(['tesseract','stdin','stdout','--psm','6'], input=buf.getvalue(),
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout.decode()


class Desktop:
    def __init__(self, vm, app, folder, *, execution_reference=None):
        self.app = app
        self.folder = folder
        self.vm = vm
        if execution_reference is not None:
            runpy.run_path(str(here/'text-profile251.py'))['verify'](vm,execution_reference)
        elif (vm/'test-mode.txt').read_text().splitlines() != [
                'ram_MiB=64', 'role=ui-development', 'disk_bytes_per_second=4194304']:
            raise ValueError('require the capped 64 MiB development overlay')
        folder.mkdir()
        self.monitor = socket.socket(socket.AF_UNIX)
        self.monitor.settimeout(10)
        self.monitor.connect(str(vm/'monitor'))
        self.receive()

    def receive(self):
        data = bytearray()
        while not data.endswith(b'(qemu) '):
            chunk = self.monitor.recv(4096)
            if not chunk:
                raise EOFError('monitor closed')
            data.extend(chunk)
        if (b'unknown command' in data or b'Error:' in data or
                b'unknown trace event' in data or b'not traceable' in data):
            raise RuntimeError(data[-200:])

    def send(self, text, delay=.15):
        self.monitor.sendall((text+'\n').encode('ascii'))
        self.receive()
        if delay:
            time.sleep(delay)

    @contextmanager
    def input_trace(self, kind):
        # Only the two synthetic gestures on the private test desktop.
        # No tracing during boot, login, shell commands or manual sessions.
        if os.environ.get('SST251_SESSION_INPUT')!=str(self.vm):
            yield
            return
        events={'mouse':('input_event_rel','escc_sunmouse_event'),
                'menu':('input_event_key_qcode','escc_sunkbd_event_in','escc_sunkbd_event_out')}
        active=[]
        try:
            for event in events[kind]:
                self.send('trace-event '+event+' on',0)
                active.append(event)
            yield
        finally:
            for event in reversed(active):
                self.send('trace-event '+event+' off',0)

    def shot(self, name):
        path = self.vm/'screen.ppm'
        path.unlink(missing_ok=True)
        # QEMU acknowledges the completed dump. Input events still need pacing.
        self.send('screendump screen.ppm', delay=0)
        with Image.open(path) as image:
            frame = image.convert('RGB')
        frame.save(self.folder/(name+'.png'))
        return frame

    def editor(self, name):
        frame = self.shot(name)
        title = words(frame, (315, 3, 840, 25))
        if not maximized(frame) or self.app not in title.lower():
            raise ValueError((name, 'expected focused '+self.app, title))
        return frame

    def position(self, x, y):
        # Clamp against the origin regardless of where the user left the cursor.
        for _ in range(17):
            self.send('mouse_move -75 -75', .1)
        while x or y:
            dx, dy = min(x,60), min(y,60)
            self.send(f'mouse_move {dx} {dy}')
            x -= dx
            y -= dy

    def click(self, x, y, trace=None):
        before = self.editor('before')
        self.position(x,y)
        target = self.editor(trace+'-target' if trace else 'target')
        rect = (x-8,y-8,x+8,y+8)
        if not ImageChops.difference(before.crop(rect),target.crop(rect)).getbbox():
            raise ValueError('pointer arrival not verified')
        try:
            self.send('mouse_button 1')
            if trace:
                self.shot(trace+'-pressed')
        finally:
            self.send('mouse_button 0')

    def writer(self):
        blank = self.editor('blank')
        # Reject a different toolbar arrangement before sending a click.
        if sha256(blank.crop((381,83,405,103)).tobytes()).hexdigest() != (
                '73c862e0371f3a606bd7ac08504176f3bb82869e0dc5a9ffee0c5f831319f697'):
            raise ValueError('unexpected Writer color button')
        self.click(392,93)
        for _ in range(12):
            time.sleep(2)
            frame = self.shot('color')
            if (words(frame,(466,344,718,362)).strip()=='Text Color'
                    and words(frame,(537,558,613,579)).strip()=='Cancel'):
                self.send('sendkey esc',2)
                self.editor('dismissed')
                return
        raise ValueError('Text Color dialog and Cancel were not observed')

    def calc(self):
        blank = self.editor('blank')
        self.click(150,119)
        time.sleep(1)
        editing = self.editor('edit')
        icons = (8,108,88,132)
        if editing.crop(icons).tobytes()==blank.crop(icons).tobytes():
            raise ValueError('formula line did not enter edit mode')
        self.send('mouse_move 60 60')
        self.send('sendkey 1',2)
        self.editor('first-key')
        for key in '2345':
            self.send('sendkey '+key)
        time.sleep(1)
        typed = self.editor('digits')
        if '12345' not in words(typed,(95,108,240,132)).replace(' ',''):
            raise ValueError('formula line did not display 12345')
        self.send('sendkey ret',2)
        frame = self.editor('committed')
        if '12345' not in words(frame,(38,151,117,165)).replace(' ',''):
            raise ValueError('A1 did not display 12345')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=('writer','calc'))
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    desk=Desktop(args.vm,args.app,args.output)
    with desk.monitor:
        getattr(desk,args.app)()
