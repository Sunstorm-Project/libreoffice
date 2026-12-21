"""Read first block entries per 32768-entry interval on the fixed SPARC desktop."""
from array import array
from hashlib import sha256
from pathlib import Path
import runpy
import sys

executed = runpy.run_path(str(Path(__file__).with_name('executed251.py')))
limit = 1 << 21
flag = 1 << 31


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(elf, trace, windows, tags):
    address, offset, text = executed['code'](elf)
    labels = tags.read_text().splitlines()
    require(len(labels) == 31 and all(line.split()[0] == str(i)
            for i, line in enumerate(labels,1)), 'incomplete phase sequence')
    data = array('I')
    require(0 < windows.stat().st_size <= (1 << 27) and data.itemsize == 4,
            'unexpected event buffer size')
    data.frombytes(windows.read_bytes())
    if sys.byteorder == 'little':
        data.byteswap()
    require(list(data[:3]) == [0x53535457, address, address+len(text)]
            and data[-1] == 0xfffffffe, 'bad interval header or trailer')
    end = data.index(0xffffffff)
    ids = data[end+1:-1]
    require(len(ids) <= limit, 'too many slots')
    verified, all_masks = {}, {}
    previous = -1
    for row,key in zip(executed['records'](trace), ids, strict=True):
        require(previous < key < limit, 'invalid block dictionary')
        previous = key
        pc, n, _, digest, count, mask = row
        if not mask & ~1 or not address <= pc < address+len(text):
            continue
        pos = pc-address
        require(not pos%4 and n > 0 and not n%4 and count > 0, 'invalid translated block')
        all_masks[key] = mask
        if pos+n <= len(text) and executed['fingerprint'](text[pos:pos+n]) == digest:
            verified[key] = (offset+pos, n)
    require(verified, 'no matching blocks')
    phase = total = missed = 0
    seen = set()
    present = set()
    grouped = []
    for j in range(3,end):
        key = data[j]
        if key & flag:
            n = key ^ flag
            require(phase <= n <= 31 and n > 0 and (not phase or seen),
                    'unordered or empty interval')
            phase = n
            seen.clear()
            grouped.append((n,array('I')))
            continue
        require(phase and key not in seen and key in all_masks and
                all_masks[key] & (1 << phase) and len(seen) < 32768,
                'invalid block entry')
        seen.add(key)
        if key in verified:
            grouped[-1][1].append(key)
            present.add(key)
            total += 1
        else:
            missed += 1
    require(seen and len(present) == len(verified), 'incomplete block coverage')
    print('text', sha256(text).hexdigest(), len(text), 'bytes')
    print('matched', len(verified), 'blocks,', total, 'entries,', len(grouped),
          'intervals, excluded', missed, 'nonmatching entries')
    return verified, grouped


if __name__ == '__main__':
    read(*map(Path, sys.argv[1:]))
