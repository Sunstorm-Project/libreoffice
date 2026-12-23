# SPDX-License-Identifier: MPL-2.0
"""Exercise linked text exchanges independently of a guest or target SDK."""
from pathlib import Path
from random import Random
import runpy

ops = runpy.run_path(str(Path(__file__).with_name('desktop-runs251.py')))
refine, augment = ops['refine'], ops['augment']


def verify(sizes, blocks, phases, fixed, rounds):
    base = 4096
    rows = []
    for size in sizes:
        rows.append((base,size))
        base += size
    wide, activity = augment(rows,blocks,phases)
    order = list(range(len(rows)))

    def counts(sequence):
        # Independent set of visited pages for every operation, editor,
        # original interval and aggregate, without the optimizer's tags.
        scopes = list(phases.values())
        for lo,hi in ((1,10),(11,22),(23,31)):
            scopes.append(sum(phases[n] for n in range(lo,hi+1)))
        for mask in phases.values():
            for size in (1,4,16,64,256,1024):
                start = (mask & -mask).bit_length()-1
                for bit in range(start,mask.bit_length(),size):
                    scopes.append(mask & (((1<<size)-1)<<bit))
        visits = {}
        pos = rows[0][0]
        for item in sequence:
            if item in fixed or rows[item][0]//4096 != (sum(rows[item])-1)//4096:
                assert pos == rows[item][0]
            for off, bits in blocks.get(item,{}).items():
                for width in (4096,8192):
                    page = (pos+off)//width
                    visits[width,page] = visits.get((width,page),0) | bits
            pos += sizes[item]
        return [sum(bool(bits & scope) for (w,_),bits in visits.items() if w == width)
                for scope in sorted(set(scopes)) for width in (4096,8192)]

    before = counts(order)
    for _ in range(rounds):
        order = refine(rows,order,activity,wide,fixed,3)
        assert sorted(order) == list(range(len(rows)))
        after = counts(order)
        assert all(x <= y for x,y in zip(after,before,strict=True))
        before = after
    return order


phases = {n:1<<(n-1) for n in range(1,32)}
# Swap a pair of small sections with one large section.
assert verify([3072,512,512,3072,1024],
              {i:{0:mask} for i,mask in enumerate([1,2,2,2,1])},
              phases,{0,3},1) == [0,4,3,1,2]
# Improving a frequent operation at the expense of a rare one is forbidden.
assert verify([3072,1024,3072,1024],
              {i:{0:mask} for i,mask in enumerate([15,8,0,7])},
              phases,{0,2},1) == [0,1,2,3]
rng = Random(477)
phases = {n:((1<<9)-1)<<((n-1)*9) for n in range(1,32)}
for _ in range(12):
    sizes = [rng.choice((128,256,512,768,1024,1536,4608)) for _ in range(70)]
    blocks = {i:{0:1<<rng.randrange(279),size-4:1<<rng.randrange(279)}
              for i,size in enumerate(sizes) if rng.randrange(6)}
    verify(sizes,blocks,phases,{2,5,9},3)
print('Unequal runs, protected operations, pinned and split sections passed')
