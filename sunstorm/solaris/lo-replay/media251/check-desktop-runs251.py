# SPDX-License-Identifier: MPL-2.0
"""Exercise linked text exchanges independently of a guest or target SDK."""
from pathlib import Path
from random import Random
import runpy

ops = runpy.run_path(str(Path(__file__).with_name('desktop-runs251.py')))
refine, augment = ops['refine'], ops['augment']


def verify(sizes, blocks, phases, fixed, rounds, distant=0, *, vacancies=False, grouped=False):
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
                for width,origin in ((4096,0),(8192,0),(8192,4096)):
                    page = (pos+off-origin)//width
                    key = (width,origin),page
                    visits[key] = visits.get(key,0) | bits
            pos += sizes[item]
        return [sum(bool(bits & scope) for (w,_),bits in visits.items() if w == width)
                for scope in sorted(set(scopes)) for width in ((4096,0),(8192,0),(8192,4096))]

    before = counts(order)
    for step in range(rounds+distant):
        order = refine(rows,order,activity,wide,fixed,3,distant=step >= rounds, vacancies=vacancies, grouped=grouped)
        assert sorted(order) == list(range(len(rows)))
        after = counts(order)
        assert all(x <= y for x,y in zip(after,before,strict=True))
        before = after
    return order


phases = {n:1<<(n-1) for n in range(1,32)}
# The fixture starts on page 1. Exchanging pages 2 and 3 preserves all
# aligned pairs and improves both pairs that begin on an odd page.
assert verify([4096]*4, {i:{0:v} for i,v in enumerate((1,2,1,2))},
              phases,{0,3},1) == [0,2,1,3]
# Exchanging pages 2 and 4 would improve the aligned middle pair but
# split both shifted pairs. The latter must veto the exchange.
assert verify([4096]*4, {i:{0:v} for i,v in enumerate((1,1,2,2))},
              phases,{0,2},1) == [0,1,2,3]
# Swap a pair of small sections with one large section.
assert verify([3072,512,512,3072,1024],
              {i:{0:mask} for i,mask in enumerate([1,2,2,2,1])},
              phases,{0,3},1) == [0,4,3,1,2]
# Neither half of the 1024-byte group is adjacent to the other.
# The 256-byte section in the middle must stay on its original page.
sizes = [2816,512,256,512,3072,1024]
blocks = {i:{0:v} for i,v in enumerate((1,2,1,2,2,1))}
assert verify(sizes,blocks,phases,{0,4},1) == list(range(6))
assert verify(sizes,blocks,phases,{0,4},1,grouped=True) == [0,5,2,4,1,3]
assert verify(sizes,blocks,phases,{0,2,4},1,grouped=True) == list(range(6))
# A missing observation cannot be crossed or used as spare space.
del blocks[2]
assert verify(sizes,blocks,phases,{0,4},1,grouped=True) == list(range(6))
# Only an unobserved pair of sections can accommodate input 1. The
# ordinary pass cannot move it. The fixed occupants must remain in place.
sizes = [3072,1024,3072,512,512]
blocks = {0:{0:1}, 1:{0:2}, 2:{0:2}}
assert verify(sizes, blocks, phases, {0,2}, 1) == list(range(5))
assert verify(sizes, blocks, phases, {0,2}, 2, vacancies=True) == [0,3,4,2,1]
assert verify(sizes, blocks, phases, {0,2,4}, 1, vacancies=True) == list(range(5))
# Improving a frequent operation at the expense of a rare one is forbidden.
assert verify([3072,1024,3072,1024],
              {i:{0:mask} for i,mask in enumerate([15,8,0,7])},
              phases,{0,2},1) == [0,1,2,3]
# Two complementary half pages separated by 64 equal-size candidates.
# Neither half can trade with the intervening pages, whose two halves
# run together in a different operation.
sizes = [2048]*132
masks = [1,2] + [4]*128 + [2,1]
blocks = {i:{0:v} for i,v in enumerate(masks)}
fixed = set(range(0,len(sizes),2))
original = list(range(len(sizes)))
assert verify(sizes, blocks, phases, fixed, 6) == original
expected = original.copy()
expected[1],expected[-1] = expected[-1],expected[1]
assert verify(sizes, blocks, phases, fixed, 6, 3) == expected
# Pinning one endpoint rules out the same exchange.
assert verify(sizes, blocks, phases, fixed | {131}, 6, 3) == original
rng = Random(477)
phases = {n:((1<<9)-1)<<((n-1)*9) for n in range(1,32)}
for _ in range(12):
    sizes = [rng.choice((128,256,512,768,1024,1536,4608)) for _ in range(70)]
    blocks = {i:{0:1<<rng.randrange(279),size-4:1<<rng.randrange(279)}
              for i,size in enumerate(sizes) if rng.randrange(6)}
    verify(sizes,blocks,phases,{2,5,9},3)
    verify(sizes,blocks,phases,{2,5,9},3,1,grouped=True)
    verify(sizes,blocks,phases,{2,5,9},3,1,vacancies=True)
for _ in range(4):
    sizes = [512]*360
    blocks = {i:{0:1<<rng.randrange(279)} for i in range(len(sizes))}
    verify(sizes,blocks,phases,{11,30,55},2,3)
    verify(sizes,blocks,phases,{11,30,55},2,3,grouped=True)
print('Distant and grouped exchanges, unequal runs, protected operations, pinned and split sections passed')
