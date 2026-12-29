"""Replay real sample and disk rows with artificial serial boundaries."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import sys
import tempfile

m = runpy.run_path(str(Path(__file__).with_name('phase-cost251.py')))


def check(vm, app, mode, folder, corrections=False):
    source = vm / ('results' if app=='calc' else 'warm-'+app)
    base = folder / (app+'-'+mode)
    for name in (base.name+'.txt',app+'-io.tsv'):
        (folder/name).write_bytes((source/name).read_bytes())
    rows = m['counts'](base.with_suffix('.txt').read_text())
    phases = ([mode,*m['edits'][app],'home','down','back','save'] if mode=='open'
              else [mode,'end'] if app=='writer' else [mode])
    if corrections:
        assert (app,mode)==('writer','open')
        phases[4:4] = ['correction-first','correction-repeat']
        io = folder/'writer-io.tsv'
        # Add two checkpoints at the last second-page sample without
        # inventing disk traffic or altering the aggregate counters.
        lines = io.read_text().splitlines(True)
        pos = max(i for i,line in enumerate(lines) if line.startswith('writer-second '))
        lines[pos+1:pos+1] = [lines[pos].replace('writer-second','writer-'+name,1)
                              for name in phases[4:6]]
        io.write_text(''.join(lines))
    tags = [app+'-'+p for p in phases]
    stream = bytearray(b'boot\r\n')
    ends = []
    for n in range(1,len(rows)+1):
        stream.extend(f'\r\nwatch251 {n}\r\n'.encode())
        ends.append(len(stream))
    log = base.with_suffix('.log')
    log.write_bytes(stream)
    stops = [len(rows)*i//(len(tags)+1) for i in range(1,len(tags)+1)]
    offsets = ''.join(f'{tag} {ends[j-1]+4}\n' for tag,j in zip(tags,stops,strict=True))
    path = base.with_suffix('.offsets')
    path.write_text(offsets)
    out = StringIO()
    coverage = []
    with redirect_stdout(out):
        if corrections:
            try:
                m['report'](vm,app,mode,True,folder)
            except ValueError:
                pass
            else:
                raise AssertionError('accepted correction probe as ordinary session')
        m['report'](vm,app,mode,True,folder,corrections=corrections,exit_samples=lambda *args: coverage.append(args))
    report = [list(map(int,line.split()[1:])) for line in out.getvalue().splitlines()]
    assert [r[1] for r in report] == stops+[len(rows)]
    assert [r[0] for r in report] == [1]+[j+1 for j in stops]
    assert max(r[2] for r in report)==max(r[1] for r in rows)
    assert max(r[3] for r in report)==max(r[3] for r in rows)
    assert [sum(r[i] for r in report) for i in (4,5,6)] == [sum(rows[-1][4:6]),*rows[-1][6:]]
    disk = dict(m['read_samples'](folder/(app+'-io.tsv')))
    start,end = (disk[base.name+'-'+n] for n in ('start','exit'))
    prior = rows[stops[-1]-1]
    assert coverage == [(base.name+'-exit', len(rows)-stops[-1],
                         end[0]-disk[tags[-1]][0], rows[-1][0]-prior[0],
                         rows[-1][2]-prior[2], rows[-1][-1]-rows[-2][-1])]
    assert [sum(r[i] for r in report) for i in (7,8)] == [end[i]-start[i] for i in (1,2)]
    for data,text in ((stream[ends[0]:],offsets),(stream+stream,offsets),
                      (stream,offsets.replace(tags[0],'wrong')),
                      (stream,''),(stream,offsets.replace(str(ends[stops[0]-1]+4),'1',1))):
        log.write_bytes(data)
        path.write_text(text)
        try:
            m['marked_points'](base,tags,len(rows))
        except ValueError:
            continue
        raise AssertionError('accepted invalid marker data')
    print(base.name,len(rows),'samples, totals and rejection cases passed')


with tempfile.TemporaryDirectory() as tmp:
    for app in m['edits']:
        for mode in ('open','reopen'):
            check(Path(sys.argv[1]),app,mode,Path(tmp))
    check(Path(sys.argv[1]),'writer','open',Path(tmp),True)
