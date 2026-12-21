"""Check page-boundary packing against independent per-phase byte coverage."""
from pathlib import Path
import random
import runpy

repack = runpy.run_path(str(Path(__file__).with_name('phase-boundaries251.py')))['repack']


def test(items, fixed=(), gap=None):
    rows, active, script = {}, {}, []
    pos = 0
    for i,(size,mask) in enumerate(items):
        if gap == i:
            script.append(None)
        script.append(i)
        rows[pos,size] = mask
        active[pos,size] = len(script)-1
        pos += size
    rows.update(dict(fixed))

    def cost():
        seen = set()
        for (start,size),mask in rows.items():
            for page in range(start//4096,(start+size-1)//4096+1):
                for bit in range(1,9):
                    if mask & (1<<bit):
                        seen.add((page,bit))
        return [sum(b == bit for _,b in seen) for bit in range(1,9)]

    initial = prior = cost()
    for parity in (0,1,0,1):
        score = repack(rows,active,script,parity)
        current = cost()
        assert all(a <= b for a,b in zip(current,prior))
        assert sum(prior)-sum(current) == score
        prior = current
        assert all(rows[k] == v for k,v in fixed)
        assert sorted(x for x in script if x is not None) == list(range(len(items)))
        pos = 0
        for j,i in enumerate(script):
            if i is None:
                assert j == gap
                continue
            size,mask = items[i]
            assert rows[pos,size] == mask and active[pos,size] == j
            pos += size
    return sum(initial)-sum(prior)


case = [(3072,2),(2048,4),(1024,2),(2048,4)]
assert test(case) == 2
# The directive separates the 2048 and 1024 byte sections. Exchanging
# only the first two leaves both masks present on both pages.
assert test(case, gap=2) == 0
assert test(case, fixed=[((4092,8), 6)]) == 0
rng = random.Random(296)
for _ in range(100):
    test([(4*rng.randint(1,800),2*rng.randint(1,255)) for _ in range(25)])
print('Boundary exchanges preserved fixed ranges, phase coverage and selector identities')
