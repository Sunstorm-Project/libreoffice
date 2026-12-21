"""Cross-check the locality model against explicit page sets."""
from collections import defaultdict
from pathlib import Path
import runpy

model = runpy.run_path(str(Path(__file__).with_name('window-order251.py')))
rows = []
at = 4092
for i in range(80):
    size = (4, 4096, 8196, 128, 512, 36)[i % 6]
    rows.append((at, size, str(i), '.text'))
    at += size
groups = [(p,[p,p+1,2]) for p in range(1,32) for _ in range(2)]
groups += [(31,[1,69])]
verified = {i:(pos-1024+size-4, 4) for i,(pos,size,_,_) in enumerate(rows) if 1 <= i <= 32 or i == 69}
blocks, activity, phases = model['masks'](rows,-1024,verified,groups)
for tag, order in model['candidates'](rows,activity,phases):
    if sorted(order) != list(range(len(rows))):
        raise AssertionError(tag)
    cost = model['pages'](rows,order,blocks,phases)
    loc = {}
    at = rows[0][0]
    for i in order:
        at += rows[i][1]
        loc[i] = at-4
    for (app,k), actual in cost.items():
        first, last = dict(calc=(1,10),writer=(11,22),draw=(23,31))[app]
        per_phase = defaultdict(set)
        intervals = 0
        for phase, keys in groups:
            if first <= phase <= last:
                pages = {loc[key]//(k*1024) for key in keys}
                intervals += len(pages)
                per_phase[phase].update(pages)
        expected = (intervals, len(set.union(*per_phase.values())),
                    sum(map(len,per_phase.values())), len(per_phase[first]),
                    len(per_phase[dict(calc=9,writer=20,draw=30)[app]]))
        if actual != expected:
            raise AssertionError((tag,app,k,actual,expected))
for pos in (rows[0][0]-4,rows[0][0]+1,at):
    try:
        model['masks'](rows,0,{1:(pos,4)},[(1,[1])])
    except ValueError:
        continue
    raise AssertionError(('accepted invalid entry',pos))
print('verified interval, application and operation page counts and invalid addresses')
