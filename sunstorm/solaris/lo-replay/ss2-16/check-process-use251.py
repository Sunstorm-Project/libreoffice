# SPDX-License-Identifier: MPL-2.0
"""Exercise counter checks and replay a complete archive with synthetic markers."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'process-use251.py'))
apps = runpy.run_path(str(here/'compare-suite251.py'))['apps']
reference = Path(sys.argv[1])
assert not ops['coverage'](reference,apps)


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('invalid evidence accepted')


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    total = 0
    for app,(folder,_,_) in apps.items():
        (root/folder).mkdir()
        io = app+'-io.tsv'
        shutil.copyfile(reference/folder/io,root/folder/io)
        for mode in ('open','reopen'):
            src = reference/folder/f'{app}-{mode}'
            dest = root/folder/src.name
            shutil.copyfile(src.with_suffix('.txt'),dest.with_suffix('.txt'))
            log = src.with_suffix('.log').read_bytes()
            insertions = []
            for m in re.finditer(rb'(?m)^watch251 ([0-9]+)',log):
                i = int(m[1])
                insertions.append((m.start(),f'process251 {i} {3*i} {i} 0 0 {2*i}\r\n'.encode()))
            total += len(insertions)
            for pos,line in reversed(insertions):
                log = log[:pos]+line+log[pos:]
            dest.with_suffix('.log').write_bytes(log)
            with dest.with_suffix('.offsets').open('w') as out:
                for row in src.with_suffix('.offsets').read_text().splitlines():
                    label,n = row.split()
                    print(label,int(n)+sum(len(v) for pos,v in insertions if pos<int(n)),file=out)
    assert ops['coverage'](root,apps)
    stream = StringIO()
    with redirect_stdout(stream):
        ops['report'](root)
    rows = stream.getvalue().splitlines()[1:]
    counts = [tuple(map(int,row.split()[1:])) for row in rows]
    assert len(rows)==31 and tuple(map(sum,zip(*counts,strict=True)))==(3*total,total,0,0,2*total)
    path = dest.with_suffix('.log')
    record = insertions[1][1]
    for bad in [b'',record*2,record.replace(b' 6 ',b' 1 '),record.replace(b' 6 ',b' 4294967296 '),
                record.replace(b' 6 ',b' -1 '),record+b'unrelated\n']:
        path.write_bytes(log.replace(record,bad,1))
        reject(ops['coverage'],root,apps)
    shutil.copyfile(src.with_suffix('.log'),path)
    reject(ops['coverage'],root,apps)
    print('Synthetic process counters reconciled',total,'samples across',len(rows),'phases')

    start = b'helper251 begin 12 3 2 370 1 17\r\n'
    stop = b'helper251 end 131 23 52 3022 2 48\r\n'
    sample = b'process251 1 20 1 1 0 0\r\nwatch251 1\r\n'
    mark = b'launch251 --norestore fresh odg 729 private\r\n'
    path.write_bytes(start+sample+stop+mark)
    assert ops['helper'](path)==((12,3,2,370,1,17),(119,20,50,2652,1,31))
    for bad in (start+sample, sample+mark, start+sample+mark, start+stop+sample+mark,
                start+sample+stop+stop+mark, start+sample+mark+stop,
                start+sample+stop+mark.replace(b'private',b'system'),
                start+sample+stop.replace(b'3022',b'2')+mark,
                start+sample+stop.replace(b'3022',b'4294967296')+mark,
                start+sample+stop.replace(b'3022',b'bad')+mark):
        path.write_bytes(bad)
        reject(ops['helper'],path)
    print('Private service interval and rejection cases passed')
