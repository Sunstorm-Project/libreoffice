"""Attribute the first matching read per desktop word per 32768-read interval.

Translation and load addresses do not identify a process. Unknown code,
single-instruction blocks and stores are excluded. The diagnostic cannot
establish exact lookup counts, bytes consumed, or residency.
"""
from array import array
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
image = runpy.run_path(str(here/'desktop-images251.py'))
check, labels = image['check'], image['labels']


def read(elf, vm):
    tags = runpy.run_path(str(here/'heap-report251.py'))['phases']()[1]
    check((vm/'tags52').read_text().splitlines() ==
          [f'{i} {tag}' for i, tag in enumerate(tags,1)], 'unexpected operations')
    exe = image['stage']['Executable'](elf.read_bytes())
    regions = image['regions'](exe)
    data = array('I')
    path = vm/'reads329'
    check(data.itemsize == 4 and 24*4 <= path.stat().st_size < (1<<27), 'trace size')
    data.frombytes(path.read_bytes())
    if sys.byteorder == 'little':
        data.byteswap()
    check(data[0] == 0x53535452 and data[1:9] == signature(exe.b), 'wrong desktop image')
    check(data[-14] == 0xffffffff and data[-2:] == array('I',[0,0xfffffffe]),
          'incomplete trace')
    coverage = data[-13:-2]
    starts = [1,9,11,20,23,30]
    for i,mask in enumerate(coverage):
        required = {2:starts[:2],3:starts[2:4],4:starts[4:]}.get(i,starts)
        check(not mask&1 and all(mask&(1<<j) for j in required),
              ('missing launch reads', labels[i], hex(mask)))
    counts = Counter()
    groups = []
    seen = set()
    phase = 0
    for value in data[9:-14]:
        if value & 0x80000000:
            n = value ^ 0x80000000
            check(0 < n <= 31 and phase <= n and (not phase or seen),
                  'bad interval sequence')
            seen.clear()
            groups.append((n,array('I')))
            phase = n
            continue
        owner, word = value >> 24, value & 0xffffff
        addr = 4*word
        check(phase and owner < len(labels) and coverage[owner]&(1<<phase)
              and word not in seen and len(seen) < 32768*5, 'invalid first read')
        check(any(lo <= addr < hi for lo,hi in regions), 'outside data ranges')
        seen.add(word)
        groups[-1][1].append(addr)
        counts[labels[owner]] += 1
    check(seen and set(starts) <= {n for n,_ in groups}, 'incomplete intervals')
    print(len(groups),'intervals,',sum(counts.values()),'first word reads',flush=True)
    print('first readers',dict(counts))
    return exe,groups


def signature(data):
    b = sha256(data).hexdigest()
    return array('I',[int(b[i:i+8],16) for i in range(0,64,8)])


if __name__ == '__main__':
    exe, groups = read(*map(Path,sys.argv[1:]))
    for name,sec in exe.sec.items():
        start,stop = sec[3], sec[3]+sec[5]
        if not any(a <= start < b for a,b in image['regions'](exe)):
            continue
        pages = set()
        count = 0
        for phase,addrs in groups:
            active = {v//4096 for v in addrs if start <= v < stop}
            count += len(active)
            pages.update(active)
        print(name,len(pages),'distinct pages,',count,'interval pages')
