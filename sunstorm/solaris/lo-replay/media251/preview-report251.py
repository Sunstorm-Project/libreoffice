"""Count rendering events in one complete guest application log, never serial tails."""
from collections import Counter
from pathlib import Path
import re,sys

def summarize(path):
    rows=[]
    for line in path.read_text(errors='replace').splitlines():
        if not line.startswith('preview251 '):
            continue
        match=re.fullmatch(r'preview251 page=(\d+) offscreen=([01]) width=(\d+) height=(\d+) super=([01]) bytes=(\d+)',line)
        if not match:
            raise ValueError('Incomplete preview event in '+str(path))
        rows.append(tuple(map(int,match.groups())))
    if not rows:
        raise ValueError('No preview events in '+str(path))
    print(path, 'render count', len(rows), 'distinct pages',len(set(r[0] for r in rows)))
    for key,count in sorted(Counter(r[1:] for r in rows).items()):
        off,w,h,super_sampling,size=key
        print('offscreen' if off else 'visible',w,h,'supersampling',super_sampling,'renders',count,'bytes each',size)
    print('Cumulative bytes rendered',sum(r[-1] for r in rows))

if __name__=='__main__':
    if len(sys.argv)<2:
        raise SystemExit('Supply per-process logs with SST251_PREVIEW_TRACE=1')
    for name in sys.argv[1:]:
        summarize(Path(name))
