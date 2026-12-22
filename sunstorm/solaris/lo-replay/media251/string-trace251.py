# SPDX-License-Identifier: MPL-2.0
"""Convert native string events to allocation numbers. Keep no addresses or text."""
from pathlib import Path
import os
import struct
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
for module, targets in [
        ('Common', 'Drawinglayer AutoCorrect Filter Save View SearchOptions Accessibility I18N'),
        ('Writer', 'Content Layout Print Table Cursor Comparison AutoFunction ObjectBar'),
        ('Calc', 'Content Layout Input Formula Revision Compatibility'),
        ('Draw', 'Layout Misc Snap Grid'), ('Discovery', '')]:
    if targets:
        command = ['../schema-branches', '--cost', root, module, *targets.split()]
    else:
        command = ['../filter-discovery']
    env = dict(os.environ, CONFIGURATION_LAYERS=f'xcsxcu:{root.as_uri()} res:{root.as_uri()}')
    buf = subprocess.check_output(['bash','-c','exec "$@" 3>&1 >&2','trace',*command],env=env)
    active = {}
    events = []
    count = markers = foreign = 0
    for key, n in struct.iter_unpack('=QQ', buf):
        if not key:
            assert n == 0
            markers += 1
            events.append((0,0))
        elif n:
            assert key not in active
            count += 1
            active[key] = count
            events.append((count,n))
        elif key in active:
            events.append((active.pop(key),0))
        else:
            foreign += 1
    assert count and markers == (3 if targets else 4) and not foreign
    print(module, count, 'allocations,',markers,'observations,',len(active),'still live')
    with Path(module+'.events').open('x') as out:
        for i,n in events:
            print(i,n,file=out)
