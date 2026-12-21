"""Positive and negative cases for the optional ordered SS2 entry stream."""
from pathlib import Path
import runpy
import struct
import sys
import tempfile

win = runpy.run_path(str(Path(__file__).with_name('windows251.py')))
exe = Path(sys.argv[1])
low, start, text = win['executed']['code'](exe)
tag = 0x80000000
h = win['executed']['fingerprint'](text[:16])
with tempfile.TemporaryDirectory() as root:
    blocks, visits, phases = (Path(root)/n for n in ('blocks','visits','phases'))
    phases.write_text(''.join(f'{i} phase{i}\n' for i in range(1,32)))
    lines = f'{low:x} 16 {h:x} {h:x} 4 6\n{low:x} 16 0 0 1 2\nend 2 0\n'
    blocks.write_text(lines)
    def read(rows):
        values = [0x53535457,low,low+len(text),*rows]
        visits.write_bytes(struct.pack('>'+str(len(values))+'I', *values))
        return win['read'](exe, blocks, visits, phases)

    end = [0xffffffff,7,15,0xfffffffe]
    valid = [tag+1,7,15,tag+1,7,tag+2,7,*end]
    hits, groups = read(valid)
    if hits != {7:(start,16)} or [(i,list(v)) for i,v in groups] != [(1,[7]),(1,[7]),(2,[7])]:
        raise AssertionError('block filtering or interval order')
    bad = [valid[:-1], valid[:-3]+[15,7,0xfffffffe],
           [tag+1,7,7,*end], [tag+2,7,tag+1,7,*end], [7,*end], [tag+3,7,*end],
           [tag+1,15,*end], [tag+1,7,tag+2,*end], [tag+1,16,*end]]
    for case in bad:
        try:
            read(case)
        except ValueError:
            continue
        raise ValueError('accepted invalid interval')
    blocks.write_text(lines.replace('end 2 0','end 2 1'))
    try:
        read(valid)
    except ValueError as exc:
        if 'overflowing' not in str(exc):
            raise
    else:
        raise ValueError('accepted dropped events')
    print('interval checks passed,',len(bad)+1,'bad inputs rejected')
