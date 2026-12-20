"""Emit suite .rodata file-page read bytes from an identity-matched SS2 run."""
import collections
import contextlib
import os
from pathlib import Path
import runpy

# Accept the same vm, block map and staged tree as faults251.py.
with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink):
    data = runpy.run_path(str(Path(__file__).with_name('faults251.py')))
names = ('libsofficeapp.so', 'libswlo.so', 'libsclo.so', 'libsdlo.so')
output = os.environ.get('SST251_LITERAL_DIR')
traffic = {n: collections.Counter() for n in names}
end = max(ops for _, ops in data['check'].values())
for offset, length in data['reads'][:end]:
    for name, kind, pos, size in data['classify'](offset, length):
        if name in traffic and kind == '.rodata':
            for page in range(pos//4096, (pos+size+4095)//4096):
                traffic[name][page] += min(pos+size, (page+1)*4096) - max(pos, page*4096)
for name in names if output else names[:1]:
    if not traffic[name]:
        raise ValueError('no read-only data traffic for '+name)
    rows = ''.join(f'{page} {count}\n' for page, count in sorted(traffic[name].items()))
    if output:
        with (Path(output)/(name+'.tsv')).open('x') as f:
            f.write(rows)
    else:
        print(rows, end='')
