# SPDX-License-Identifier: MPL-2.0
"""Check the final SS2 class bindings against a complete pre-class stage."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'shared-classes251.py'))
bound = runpy.run_path(str(here/'bound-layout251.py'))
stage, audit, main, check = (ops[k] for k in ('stage','audit','main','check'))


def resolve(exe, name):
    # Independent SysV ELF hash walk in the first image searched. No
    # target dictionary, iteration order or symbol from the changed file.
    value = 0
    for b in name:
        value = 16*value + b
        value = (value ^ ((value & 0xf0000000) >> 24)) & 0x0fffffff
    base = exe.sec['.hash'][4]
    buckets, count = exe.unpack('II',base)
    i = exe.word(base+8+4*(value%buckets))
    seen = set()
    while i:
        check(i < count and i not in seen, 'invalid SysV link')
        seen.add(i)
        key, addr, size, info, other, index = exe.unpack('IIIBBH',exe.ds[4]+16*i)
        if exe.t[key:exe.t.index(0,key)] == name:
            check(index and addr and size and info == 33 and not other and
                  stage['version'](exe,i) == 1, 'ambiguous class resolution')
            return addr
        i = exe.word(base+8+4*(buckets+i))
    raise ValueError('absent class in executable')


def targets(image, other, exe, allowed):
    kept = {v for v,_,_ in struct.iter_unpack('>III', other.bytes('.rela.dyn'))}
    counts = Counter()
    for v,info,addend in struct.iter_unpack('>III', image.bytes('.rela.dyn')):
        if v in kept:
            continue
        symbol = image.names[info >> 8]
        check(symbol in allowed and not addend and symbol not in ops['classes'],
              'unexpected prebound object')
        sections = [s for s in ops['addr']['loads'](image) if s[0] == 1 and s[6]&2
                    and s[2] <= v and v+4 <= s[2]+s[4]]
        check(len(sections)==1, 'missing writable segment')
        _, off, addr, *_ = sections[0]
        check(other.word(off+v-addr) == resolve(exe,symbol), 'executable search mismatch')
        counts[symbol[:4].decode()] += 1
    return counts


def invalid(old, new, exe, offset, i, excluded):
    verify, reject, flip = (audit[k] for k in ('verify','reject','flip'))
    for label, damaged, blocked in (
            ('wrong desktop address', flip(new,offset), excluded),
            ('unrelated image change', flip(new,new.sec['.text'][4]), excluded),
            ('ineligible symbol or relocation',new,excluded | {old.names[i]})):
        reject(lambda: verify(old,damaged,exe,blocked,shared_classes=True),label)
    key = old.names[i]
    for field, mask in ((12,0x30), (13,3)):
        # STB_WEAK to STB_GLOBAL, then default to protected visibility.
        b = bytearray(old.b)
        b[old.ds[4]+16*i+field] ^= mask
        eligible, blocked = ops['inventory'](type(old)(bytes(b)))
        check(key in blocked and key not in eligible, 'accepted incompatible class')
    data = bytearray(old.b)
    struct.pack_into('>I',data,old.sec['.dynamic'][4],16)
    reject(lambda: ops['ordinary'](type(old)(bytes(data))), 'nonstandard lookup scope')


def compare(a,b):
    reports = []
    for p in (a,b):
        _, funcs = ops['calls']['inventory'](p)
        exe = ops['addr']['Executable']((p/main).read_bytes())
        costs = {}
        for name in stage['apps']:
            image = stage['Elf']((p/name).read_bytes())
            refs = bound['streams'](image,funcs)
            for size in (4096,8192):
                for reverse in (False,True):
                    for key,values in bound['combined'](exe,image,refs,reverse,size).items():
                        costs[name,size,*key] = values
        reports.append(costs)
    outcomes = Counter()
    for key,old in reports[0].items():
        new = reports[1][key]
        for x,y in zip(old,new,strict=True):
            outcomes['fewer' if y < x else 'more' if y > x else 'unchanged'] += 1
        if key[-2:] == ('eager','desktop-first'):
            print(*key,old,new)
    print('modeled lookup misses',dict(outcomes))
    check(not outcomes['more'] and outcomes['fewer'], 'lookup cost regression')


def restore_names(before, after):
    # Undo only the string pool and st_name fields. Leave every other
    # byte, including symbol attributes, to the inverse relocation check.
    check(before.ds == after.ds and before.ss == after.ss and
          before.names == after.names, 'desktop symbol identity')
    check(Counter(before.t.split(b'\0')) == Counter(after.t.split(b'\0')),
          'desktop string pool contents')
    check(before.pinned() == after.pinned(), 'non-symbol consumers')
    for i in before.pinned():
        check(before.t[i:before.t.index(0,i)] == after.t[i:after.t.index(0,i)],
              'moved dependency or version string')
    data = bytearray(after.b)
    data[before.ss[4]:before.ss[4]+len(before.t)] = before.t
    for i,sym in enumerate(before.sy):
        struct.pack_into('>I',data,before.ds[4]+16*i,sym[0])
    return type(before)(bytes(data))


def verify(control, candidate, *sdk):
    manifest = ops['addr']['audit']['manifest']
    a,b = map(manifest,(control,candidate))
    check(a.keys() == b.keys() and all(a[k][1] == b[k][1] for k in a),
          'changed package membership or mode')
    root = Path('libreoffice/program')
    old, new = [p/'tree'/root for p in (control,candidate)]
    for program in (old,new):
        stage['verify'](program)
    _, clients, exe, excluded, allowed = ops['select'](control/'tree',sdk)
    changes = {k for k in a if a[k] != b[k]}
    check(changes <= {root/n for n in clients | {main}} and
          all(root/n in changes for n in (main,*stage['apps'])), 'wrong class clients')
    totals = Counter()
    for name in sorted(clients | {main}):
        cls = ops['addr']['Executable'] if name == main else stage['Elf']
        x = cls((old/name).read_bytes())
        rows = list(ops['addr']['slots'](x,allowed,shared_classes=True))
        check(bool(rows) == (root/name in changes), 'incomplete class pass')
        if not rows:
            continue
        y = cls((new/name).read_bytes())
        if name == main:
            placed = restore_names(x,y)
            check(ops['desktop_names'](new,placed).b == y.b, 'desktop placement drift')
            y = placed
        count,offset,i = audit['verify'](x,y,exe,excluded,shared_classes=True)
        details = targets(x,y,exe,allowed)
        check(count == len(rows) == sum(details.values()), 'class count mismatch')
        invalid(x,y,exe,offset,i,excluded)
        totals.update(details)
        writes = audit['core']['writes']
        print(name,len(x.now),len(y.now),writes(x),writes(y),dict(details))
    print('verified',len(changes),'images',dict(totals))
    compare(old,new)


if __name__ == '__main__':
    verify(*map(Path,sys.argv[1:]))
