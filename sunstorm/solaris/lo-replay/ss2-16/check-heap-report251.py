"""Host-side checks for the private SS2 allocation trace reader."""
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
import runpy

api = runpy.run_path(str(Path(__file__).with_name('heap-report251.py')))
groups, names = api['phases']()
assert len(names) == 31 and sum(len(row[3]) for row in groups) == 25
assert [row[2] for row in groups] == [1, 9, 11, 20, 23, 30]
resolve = api['resolver']([(0x10000,0x20000,0,'soffice.bin'),
                           (0x30000,0x38000,0,'libstdc++.so.6'),
                           (0x40000,0x43000,0,'libconfigmgrlo.so')],
                          [(0x100,0x400,'/tmp/build/vcl/source/app/test.o')])
assert resolve(0x10100)[0] == 'vcl/source/app/test.o'
assert resolve(0x10400)[0] == 'soffice.bin'
assert resolve(0x20000)[0] == '[unmapped]'
assert api['owner']([resolve(0x30018), resolve(0x10110)]) == 'vcl/source/app/test.o'
data = ['phase 1 2 144 3 600 5 732 0 0', '1 80 30010 10100',
        '2 40 40124 10200', '2 24 30010 103fc']
out, detail = StringIO(), StringIO()
with redirect_stdout(out):
    n, owners, chains, small = api['summarize'](iter(data), 1, 2, resolve, 'calc-first', detail)
assert n == 1 and owners == {'vcl/source/app/test.o':104, 'libconfigmgrlo.so':40}
assert sum(small.values()) == 2 and sum(chains.values()) == 144
assert out.getvalue().split() == 'calc-first 144 3 80 600 5 732 2 0 0'.split()
assert 'startup\tvcl/source/app/test.o\tlibstdc++.so.6' in detail.getvalue()
for line, value in [(0,'phase 1 2 145 3 600 5 732 0 0'),
                    (0,'phase 1 3 144 3 600 5 732 0 0'),(0,'bad 2'),
                    (2,'3 40 10100'),(1,'0 80 10100'),(1,'1 -1 10100')]:
    bad=data.copy()
    bad[line]=value
    try:
        api['summarize'](iter(bad), 1, 2, resolve, 'calc-first', StringIO())
    except ValueError:
        continue
    raise AssertionError(value)
with TemporaryDirectory() as folder:
    p = Path(folder)/'draw-open.log'
    text = 'heapmap251 10000 20000 0 soffice.bin\nheapmap251 70000 8000 0 libc.so.1\n'
    p.write_text(text+'heapmap251 end\n')
    assert len(api['mappings'](p.parent,'draw','open')) == 2
    for invalid in [text, text.replace('70000','20000')+'heapmap251 end\n']:
        p.write_text(invalid)
        try:
            api['mappings'](p.parent,'draw','open')
        except ValueError:
            continue
        raise AssertionError('invalid map accepted')
print('heap trace reader checked 6 launches, 25 checkpoints, cohorts, call chains and malformed inputs')
