"""Report whole-disk deltas separately from process counters for SS2 shortcut pairs."""
from pathlib import Path
from itertools import groupby
import sys
def io(path):
    data={}
    prev=None
    for line in path.read_text().splitlines():
        tag,t,*rest=line.split()
        count=tuple(map(int,rest))
        assert len(count)==8 and not any(count[4:])
        if prev:
            assert all(a>=b for a,b in zip(count,prev))
        prev=count
        data[tag]=count
    return data
def compare(a,b):
    assert list(a)==list(b)
    print('interval read_MiB_A read_MiB_B write_MiB_A write_MiB_B reads_A reads_B')
    prev=None
    for tag in a:
        if prev and not tag.endswith('-base'):
            print(tag,*(round((r[tag][i]-r[prev][i])/1048576,2) for i in (0,1) for r in (a,b)),*(r[tag][2]-r[prev][2] for r in (a,b)))
        prev=tag
    for start,end in [('test-base','saved'),('again-base','reopen')]:
        if end in a:print(start,end,'MiB read',*(round((r[end][0]-r[start][0])/1048576,2) for r in (a,b)))
def process(path):
    rows=[list(map(int,line.split())) for line in path.read_text().splitlines()[1:]]
    print(path.name,'idle_start end brkKiB rssKiB cpuMs major')
    for _,group in groupby(rows,key=lambda r:r[-1]):
        run=list(group)
        a,b=run[0],run[-1]
        if b[0]-a[0]>=10 and sum(b[4:6])-sum(a[4:6])<20*(b[0]-a[0]):
            print(a[0]-rows[0][0],b[0]-rows[0][0],a[3],a[1],sum(a[4:6]),a[-1])
if __name__=='__main__':
    tags=sys.argv[1:] or ['k16a','k16b']
    compare(*(io(Path(t+'-io.tsv')) for t in tags))
    for t in tags:
        for mode in ('test','again'):
            path=Path('../ss2-ui32')/(t+'-strip-calc-'+mode+'.txt')
            if path.exists():process(path)
