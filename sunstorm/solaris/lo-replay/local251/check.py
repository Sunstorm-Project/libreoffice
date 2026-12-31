# SPDX-License-Identifier: MPL-2.0
"""Fast offline checks. No Docker daemon, credentials or live guests required."""
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile
from unittest.mock import patch

from PIL import Image

here = Path(__file__).resolve().parent
runner = runpy.run_path(str(here/'run.py'))
Desktop = runpy.run_path(str(here.parent/'ss2-16/exercise-controls251.py'))['Desktop']


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


class Monitor:
    def __init__(self, path):
        self.path = path
        self.replies = iter([b'OK\r\n(qe', b'mu) '])

    def sendall(self, data):
        assert data == b'screendump screen.ppm\n'

    def recv(self, size):
        chunk = next(self.replies)
        if chunk == b'mu) ':
            Image.new('RGB',(12,8),'white').save(self.path)
        return chunk


for script in here.glob('*.sh'):
    subprocess.run(['bash','-n',script],check=True)
with tempfile.TemporaryDirectory() as folder:
    vm = Path(folder)
    desk = Desktop.__new__(Desktop)
    desk.vm = desk.folder = vm
    path = vm/'screen.ppm'
    path.write_bytes(b'stale')
    desk.monitor = Monitor(path)
    with patch('time.sleep',side_effect=AssertionError('unneeded screenshot delay')):
        assert desk.shot('confirmed').size == (12,8)
    desk.monitor.replies = iter([b'Error: failure\r\n(qemu) '])
    try:
        desk.shot('failed')
    except RuntimeError:
        pass
    else:
        raise AssertionError('failed monitor command was accepted')
    assert not path.exists()
    marker = vm/'owner251'
    marker.write_text(str(vm))
    value = runner['digest'](marker)
    runner['check'](marker,value)
    link = vm/'link'
    link.symlink_to(marker)
    reject(lambda: runner['check'](link,value))
    marker.write_text('another run')
    reject(lambda: runner['check'](marker,value))
    with patch.object(sys,'argv',['quit.py',str(vm),str(vm)]), patch.object(
            socket,'socket',side_effect=AssertionError('unowned guest contacted')):
        reject(lambda: runpy.run_path(str(here/'quit.py')))
print('Shell syntax, monitor acknowledgement, stale frame, guest ownership and hash checks passed')
