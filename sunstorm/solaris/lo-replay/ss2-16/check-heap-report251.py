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
    n, owners, chains, small, _ = api['summarize'](iter(data), 1, 2, resolve, 'calc-first', detail)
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
filters = api['frame_filters'](['libsc.so', 'libsc.so=Breaks', 'never.o'], {'libsc.so'})
frames = StringIO()
stack = {1: ('libsc.so', 'libsc.so+1 UpdatePageBreaks'),
         2: ('libsc.so', 'libsc.so+2 Other'), 3: ('other.so', 'other.so+3 Breaks')}
sample = ['phase 1 2 144 3 150 6 200 0 0', '1 80 3 1 1', '2 40 2', '2 24 3']
with redirect_stdout(StringIO()):
    api['summarize'](iter(sample), 1, 2, stack.__getitem__, 'test', StringIO(),
                     frames=(filters, frames))
assert frames.getvalue().splitlines() == [
    'test\tlibsc.so\t120\t2', 'test\tlibsc.so=Breaks\t80\t1', 'test\tnever.o\t0\t0']
for queries in (['libsc.so='], ['=foo'], ['a', 'a'], ['missing=foo'], ['a\tb']):
    try:
        api['frame_filters'](queries, {'libsc.so'})
    except ValueError:
        continue
    raise AssertionError(queries)

# A process beginning at marker 11 closes its first interval at Writer open.
edit = ['phase 3 12 144 3 150 6 200 0 0', '11 80 3 1 1', '12 40 2', '12 24 2']
with redirect_stdout(StringIO()):
    *_, cohorts = api['summarize'](iter(edit), 11, 12, stack.__getitem__, 'writer-edit', StringIO())
assert cohorts == {(0, 'other.so'): [80, 1], (1, 'libsc'): [64, 2]}
markers = ('writer-open', 'writer-edit', 'writer-break')
output = StringIO()
prior = {(0, 'other.so'): [120, 2]}
api['write_cohorts'](output, markers, 1, prior, cohorts)
assert output.getvalue().splitlines() == [
    'writer-edit\twriter-open\tother.so\t80\t1', 'writer-edit\twriter-edit\tlibsc\t64\t2']
for old, new in [(cohorts, [81, 1]), (cohorts, [80, 2]), ({}, [0, 1])]:
    try:
        api['write_cohorts'](output, markers, 2, old, {(0, 'other.so'): new})
    except ValueError:
        continue
    raise AssertionError('an earlier cohort grew')
print('heap trace reader checked 6 launches, 25 checkpoints, cohorts, call chains and malformed inputs')

# Compare against an independent byte-level union, including a record
# replaced without a matching free. An empty allocation covers no bytes.
dense = ['phase 3 12 296 4 296 4 296 0 1 dense8192',
         '11 32 @1ff0 1', '12 8 @2008 3', '12 0 @4000 3', '12 256 @7f00 3']
pages = StringIO()
with redirect_stdout(StringIO()):
    api['summarize'](iter(dense), 11, 12, stack.__getitem__, 'writer-edit',
                     StringIO(), pages=pages)
assert pages.getvalue().splitlines() == [
    'writer-edit\t4096\t[all]\t3\t288\t12000\t3\t2\t1\t1\t1\t8',
    'writer-edit\t4096\t[shared]\t1\t16\t4080\t1\t1\t0\t0\t1\t-',
    'writer-edit\t4096\tlibsc\t1\t16\t4080\t1\t1\t1\t0\t0\t-',
    'writer-edit\t4096\tother.so\t1\t256\t3840\t1\t0\t0\t1\t0\t-',
    'writer-edit\t8192\t[all]\t3\t288\t24288\t3\t2\t1\t1\t1\t8',
    'writer-edit\t8192\t[shared]\t1\t16\t8176\t1\t1\t0\t0\t1\t-',
    'writer-edit\t8192\tlibsc\t1\t16\t8176\t1\t1\t1\t0\t0\t-',
    'writer-edit\t8192\tother.so\t1\t256\t7936\t1\t0\t0\t1\t0\t-']
for width in (4096, 8192):
    for pairs in ([], [(0, 0)], [(0, 8192)], [(8, 16384), (32, 88), (16000, 2048)],
                  [(256, 64), (320, 64), (4500, 1), (8191, 129), (8192, 1024)]):
        occupied = api['occupied']([(pos,n,True,'a') for pos,n in pairs],width)
        seen = set().union(*(range(pos,pos+n) for pos,n in pairs))
        assert {k:row[0] for k,row in occupied.items()} == {
            k:sum(x//width == k for x in seen) for k in {x//width for x in seen}}
for bad in (edit, dense[:1]+dense[2:3]+dense[1:2]+dense[3:],
            *[[line.replace('@2008', value) for line in dense]
              for value in ('@1ff0', '@-1', '@ffffffff', '@abcdef', '2008')]):
    try:
        with redirect_stdout(StringIO()):
            api['summarize'](iter(bad), 11, 12, stack.__getitem__, 'writer-edit',
                             StringIO(), pages=StringIO())
    except ValueError:
        continue
    raise AssertionError('invalid positions accepted')
print('page union, sparse pages, cohorts, mixed owners and malformed positions passed')

# A logical 2032-byte string must never be classified as a pool chunk.
sal = api['resolver']([(0x10000,0x20000,0,'libuno_sal.so.3'),
                       (0x20000,0x30000,0,'libconfigmgrlo.so')], [])
rows = ['phase 1 2 2052 2 2052 2 2052 0 0', '1 2032 10110 20100', '2 20 10110 20200']
with redirect_stdout(StringIO()):
    *_, strings = api['summarize'](iter(rows), 1, 2, sal, 'calc-first', StringIO(), strings=True)
assert strings == {(0, 'libconfigmgrlo'): [2032, 1], (1, 'libconfigmgrlo'): [20, 1]}
for bad in ['2 20 20100', '2 0 10110 20200']:
    try:
        api['summarize'](iter(rows[:2]+[bad]), 1, 2, sal, 'calc-first', StringIO(), strings=True)
    except ValueError as error:
        assert 'missing SAL' in str(error)
    else:
        raise AssertionError('unexpected logical string record')
print('string caller, size and backing allocation separation passed')
for header in ['phase 1 2 0 0 0 0 0 0 0', rows[0][:-3] + '1 0', rows[0][:-3] + '0 1']:
    try:
        api['summarize'](iter([header] + rows[1:]), 1, 2, sal, 'calc-first',
                         StringIO(), strings=True)
    except ValueError as error:
        assert 'incomplete string lifetime' in str(error)
    else:
        raise AssertionError('accepted incomplete string trace')
