"""Exact re-reads of immutable UFS file ranges. Includes filesystem read-ahead."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,sys,runpy,contextlib,os
# Reuse the counter checks, UFS and ELF classifications in faults251.py.
with open(os.devnull,'w') as sink,contextlib.redirect_stdout(sink),contextlib.redirect_stderr(sink):
    data=runpy.run_path(str(Path(__file__).with_name('faults251.py')))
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
if os.getenv('SST251_SCROLL_PAGES')=='1':
    # File offsets, not virtual addresses. Include all read-ahead intersecting .text.
    common=[]
    print('app down_pages back_pages both_pages')
    for app in ('calc','writer','draw'):
        tags=[app+'-'+suffix for suffix in ('home','down','back')]
        if not any(tag in check for tag in tags):
            continue
        start,turn,end=[check[tag][1] for tag in tags]
        if not start < turn < end:
            raise ValueError(tags)
        pair=[]
        for lo,hi in ((start,turn),(turn,end)):
            pages=set()
            for off,length in reads[lo:hi]:
                for name,section,pos,n in data['classify'](off,length,full_path=True):
                    if section=='.text' and name.endswith('/libsofficeapp.so'):
                        pages.update(range(pos//4096,(pos+n+4095)//4096))
            if not pages:
                raise ValueError('missing shared core text reads for '+app)
            pair.append(pages)
        overlap=pair[0]&pair[1]
        print(app,len(pair[0]),len(pair[1]),len(overlap))
        common.append(overlap)
    if not common:
        raise ValueError('missing scroll phases')
    print('shared across',len(common),'apps',len(set.intersection(*common)))
    sys.exit(0)
by_section=os.getenv('SST251_BY_SECTION')=='1'
detail=by_section or os.getenv('SST251_BY_FILE')=='1'
if detail:
    table=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    table.writerow(('start','end','path','category','read_bytes','distinct_bytes','reread_bytes'))
else:
    print('start end category read_MiB distinct_MiB reread_MiB')
phases=[('test-base','blank'),('blank','formula'),('formula','recalc'),('recalc','back'),('back','saved'),('again-base','reopen')]
tags=list(check)
if tags and tags[0] in ('writer-open-start','calc-open-start','draw-open-start'):
    phases=[]
    cumulative=os.getenv('SST251_CUMULATIVE')=='1'
    for a,b in zip(tags,tags[1:]):
        if a.endswith('-open-start'):
            baseline=a
        if not b.endswith('-open-start'):
            phases.append((baseline if cumulative else a,b))
    if os.getenv('SST251_OPEN_ONLY')=='1':
        phases=[(a,b) for a,b in phases if b.endswith('-open')]
for first,last in phases:
    spans=defaultdict(list)
    totals=Counter()
    unique=Counter()
    for off,length in reads[check[first][1]:check[last][1]]:
        for name,section,pos,n in data['classify'](off,length,full_path=True):
            if name.startswith('['):continue
            kind='text' if section=='.text' else 'link' if section in metadata else 'other'
            if by_section:
                kind=section or 'unclassified'
            spans[name,kind].append((pos,pos+n))
            totals[kind]+=n
    for (name,kind),items in spans.items():
        size=union(items)
        unique[kind]+=size
        if detail:
            read=sum(b-a for a,b in items)
            assert read>=size
            table.writerow((first,last,name,kind,read,size,read-size))
    if detail:continue
    for category in ['text','link','other']:
        a,b=totals[category],unique[category]
        assert a>=b
        print(first,last,category,*(round(v/1048576,3) for v in (a,b,a-b)))
