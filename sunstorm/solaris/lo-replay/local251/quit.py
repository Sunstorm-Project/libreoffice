# SPDX-License-Identifier: MPL-2.0
"""Terminate only the private QEMU instance registered by this invocation."""
from pathlib import Path
import socket
import sys

vm, owner = map(Path, sys.argv[1:])
if (vm/'owner251').read_text().strip() != str(owner):
    raise ValueError('unowned guest')
with socket.socket(socket.AF_UNIX) as monitor:
    monitor.settimeout(10)
    monitor.connect(str(vm/'monitor'))
    data = b''
    while not data.endswith(b'(qemu) '):
        chunk = monitor.recv(4096)
        if not chunk:
            raise EOFError
        data += chunk
    monitor.sendall(b'quit\n')
