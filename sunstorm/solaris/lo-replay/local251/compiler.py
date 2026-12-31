#!/usr/bin/python3 -IB
# SPDX-License-Identifier: MPL-2.0
"""One slot per panel object. Only cache the known single-source GCC invocation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

args = ['/opt/cross/bin/' + Path(sys.argv[0]).name, *sys.argv[1:]]
if len(args) < 5 or args[-4] != '-c' or args[-2] != '-o':
    os.execv(args[0], args)
obj = Path(args[-1])
if obj.parent not in (Path('/build/panel/control'), Path('/build/panel/trial')):
    raise ValueError(obj)
slot = Path('/build/objects') / obj.parent.name / obj.name
slot.mkdir(parents=True, exist_ok=True)
# Include expanded headers, line markers, flags, compiler identity and include order.
# Never store the preprocessed translation unit on disk.
key = hashlib.sha256(json.dumps([os.environ['BASELINE'], os.getcwd(), args]).encode())
with subprocess.Popen([*args[:-4], '-E', '-dD', args[-3]], stdout=subprocess.PIPE) as pp:
    for block in iter(lambda: pp.stdout.read(65536), b''):
        key.update(block)
    if pp.wait():
        sys.exit(pp.returncode)
item = slot / 'unit'
receipt = slot / 'receipt'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if receipt.exists() and item.exists() and receipt.read_text() == key.hexdigest() + digest(item):
    print('reuse', obj, file=sys.stderr)
    shutil.copyfile(item, obj)
else:
    print('compile', obj, file=sys.stderr)
    subprocess.run(args, check=True)
    shutil.copyfile(obj, slot/'next')
    (slot/'next').replace(item)
    receipt.write_text(key.hexdigest() + digest(obj))
