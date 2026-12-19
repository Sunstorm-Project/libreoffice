"""Extract exact input section ranges from the Solaris merged GNU ld map."""
import re,sys
from pathlib import Path
section=False
intervals=[]
for line in Path(sys.argv[1]).open(errors='replace'):
    if line.startswith('.text '):
        section=True
        continue
    if not section: continue
    if line.startswith('.'):break
    m=re.match(r' +(?:\.text\S*\s+)?0x([a-f0-9]+)\s+0x([a-f0-9]+)\s+(\S+\.o\)?)\s*$',line)
    if not m:continue
    a,n,obj=m.groups()
    a,n=int(a,16),int(n,16)
    if not n:continue
    path=re.sub(r'^.*?/(CxxObject|CObject|GenCxxObject|GenCObject)/','',obj)
    # The size and function-section builds mirror project paths beneath
    # per-build directories. Keep the module and distinguish same-name units.
    path=re.sub(r'^/tmp/shared251\.[^/]+/(?:split/)?','',path)
    path=re.sub(r'^/tmp/hb-size251\.[^/]+/','harfbuzz/',path)
    if path.startswith('/out/media251/'):path='port/'+path.split('/out/media251/')[1]
    if path.startswith('/'):path='extra/'+path.rsplit('/',1)[-1]
    intervals.append((a,a+n,path))
assert intervals and all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
for a,b,path in intervals:print(a,b,path,sep='\t')
