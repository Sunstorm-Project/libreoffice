# SPDX-License-Identifier: MPL-2.0
"""Refresh the four Motif dlsym keys in a private desktop link profile."""
from pathlib import Path
import sys

profile = Path(sys.argv[1])
pool = profile/'pool.bin'
data = pool.read_bytes()
builder = (profile/'objects/overlay/0667/motif-builder251.o').read_bytes()
for name, version in [('form', 30), ('begin_form', 30), ('popup', 4), ('embedded_canvas', 2)]:
    old, new = (f'sst251_{name}_v{v}\0'.encode('ascii') for v in (version, version+1))
    if (old in builder or new not in builder or len(old) != len(new)
            or data.count(old) != 1 or new in data or data.index(old) % 8):
        raise ValueError(('review desktop pool', name))
    data = data.replace(old, new)
pool.write_bytes(data)
