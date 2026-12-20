"""Replay the three SPARC module links with independent application profiles."""
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
work = Path.cwd()
profile, view, calc, slides, doc, sax, hint, runtime, old = (
    Path(x).resolve(strict=True) for x in sys.argv[1:])
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1', SST251_SHARED_UNWIND=str(runtime))
import desktop251 as d

flags = [*d.flags, '-Wl,-T,'+str(here/'readonly-frames251.ld'), '-Wl,--gc-sections']
start = d.start
weights = runpy.run_path(str(here/'block-order251.py'))['weights']
prepare = runpy.run_path(str(here/'phase-order251.py'))['prepare']
compare = runpy.run_path(str(here/'check-phase-order251.py'))['compare']
tags = [line.split() for line in (profile/'tags52').read_text().splitlines()]
expected = ('calc',)*10 + ('writer',)*12 + ('draw',)*9
if ([int(bit) for bit, tag in tags] != list(range(1, 32))
        or tuple(tag.partition('-')[0] for bit, tag in tags) != expected
        or len({tag for bit, tag in tags}) != len(tags)):
    raise ValueError('expected SS2 phase markers 1 through 31')
applications = {'libswlo.so': 'writer', 'libsclo.so': 'calc', 'libsdlo.so': 'draw'}
for folder in ('control', 'candidate', 'raw'):
    (work/folder).mkdir()


def link(name, source, script, order, omit, mode):
    out = work/mode
    d.logs = out/'logs'
    d.logs.mkdir(exist_ok=True)
    d.liblists[name] = source/(name+'.list')
    d.flags = [*flags, '-Wl,--version-script='+str(script),
               '-Wl,--section-ordering-file='+str(order), '-Wl,-Map='+str(out/(name+'.layout'))]
    if d.link(name, out, omit=omit):
        raise RuntimeError((d.logs/name).read_text()[-1600:])
    sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', '-o', out/(name+'.stripped'),
            out/name], check=True)


for name, source, script, order, omit in (
        ('libswlo.so', view/'sw', doc/'candidate/libswlo.so.map', 'libswlo.so.order',
         {'libmsfilterlo.so', 'libicglo.so', 'libtextconversiondlgslo.so'}),
        ('libsclo.so', calc, calc/'calc.map', 'calc.order',
         {'libicui18n.so.78', 'liborcus-parser-0.21.so.0', 'libtextconversiondlgslo.so', 'libforuilo.so'}),
        ('libsdlo.so', slides, slides/'draw.map', 'draw.order',
         {'libxmlsecurity.so', 'libicglo.so', 'libtextconversiondlgslo.so', 'libmsfilterlo.so', 'libooxlo.so'})):
    sheet = source == calc
    os.environ['SST251_RELATIVE_OBJECT'] = (sax/'inputs').read_text().split()[1] if sheet else str(view/'runs.o')
    d.start = [*start, hint if sheet else d.root/'preview-demand/hint.o']
    link(name, source, script, source/order, omit, 'control')
    previous = calc if sheet else old/'readonly'
    sp.run(['cmp', previous/name, work/'control'/(name+'.stripped')], check=True)
    scores = weights(profile/name, profile/(name+'.69.matched'))
    # Different processes reuse virtual addresses. Restrict every module
    # to the intervals after its own application markers.
    active = sum(1 << int(bit) for bit, tag in tags if tag.startswith(applications[name]+'-'))
    trace = work/(name+'.tsv')
    trace.write_text(''.join(f'{n}\t{mask & active}\n' for n, (mask, _) in scores.items() if mask & active))
    target = work/(name+'.ld')
    print(name, len(scores), flush=True)
    prepare(work/'control'/name, work/'control'/(name+'.layout'), source/order, trace, target)
    link(name, source, script, target, omit, 'candidate')
    compare(work/'control'/name, work/'candidate'/name, trace, active)
    (work/'candidate'/(name+'.stripped')).rename(work/'raw'/name)
