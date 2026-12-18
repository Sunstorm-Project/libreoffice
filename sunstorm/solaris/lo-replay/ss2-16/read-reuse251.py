"""Exact re-reads of immutable UFS file ranges. Includes filesystem read-ahead."""
from collections import Counter,defaultdict
import sys,runpy,contextlib,os
# Reuse the counter checks, UFS and ELF classifications in faults251.py.
with open(os.devnull,'w') as sink,contextlib.redirect_stdout(sink),contextlib.redirect_stderr(sink):
    data=runpy.run_path('faults251.py')
reads=data['reads']
check=data['check']
metadata={'.dynstr','.dynsym','.hash','.gnu.version','.gnu.version_r','.rela.dyn','.rela.plt','.dynamic'}
def union(items):
    stop=0
    size=0
    for a,b in sorted(items):
        size+=max(0,b-max(a,stop))
        stop=max(stop,b)
    return size
print('start end category read_MiB distinct_MiB reread_MiB')
phases=[('test-base','blank'),('blank','formula'),('formula','recalc'),('recalc','back'),('back','saved'),('again-base','reopen')]
tags=list(check)
if tags and tags[0] in ('writer-open-start','calc-open-start','draw-open-start'):
    phases=list(zip(tags,tags[1:]))
    # Compare cumulative unions to find newly touched bytes after startup.
    if os.getenv('SST251_CUMULATIVE')=='1':
        phases=[(tags[0],end) for end in tags[1:]]
for first,last in phases:
    spans=defaultdict(list)
    totals=Counter()
    unique=Counter()
    for off,length in reads[check[first][1]:check[last][1]]:
        for name,section,pos,n in data['classify'](off,length,full_path=True):
            if name.startswith('['):continue
            kind='text' if section=='.text' else 'link' if section in metadata else 'other'
            spans[name,kind].append((pos,pos+n))
            totals[kind]+=n
    for (_,kind),items in spans.items(): unique[kind]+=union(items)
    for category in ['text','link','other']:
        a,b=totals[category],unique[category]
        assert a>=b
        print(first,last,category,*(round(v/1048576,3) for v in (a,b,a-b)))
