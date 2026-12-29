# SPDX-License-Identifier: MPL-2.0
"""Check the entire paired installation, then count lookup steps in fixed streams."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
support = runpy.run_path(str(here/'support-index251.py'))
probes = runpy.run_path(str(here/'resident-probes251.py'))
idx, check = support['idx'], support['check']
program = support['program']
Elf = idx['Elf']


manifest = runpy.run_path(str(here/'check-program251.py'))['manifest']


def verify(a, b):
    # Construct the expected table from the old traversal, independently of
    # the writer. Even unused hash links, padding and load addresses matter.
    pos, count, chains = idx['index'](a)
    expected = bytearray(a.b)
    removed = []
    for key, seq in chains.items():
        kept = []
        for i in seq:
            _, value, size, info, visibility, section = a.sy[i]
            if (value == size == visibility == section == 0 and
                    info >> 4 == 1 and info & 15 in (1, 2)):
                removed.append(i)
                struct.pack_into('>I', expected, pos+8+4*(count+i), 0)
            else:
                kept.append(i)
        for at, value in zip([key]+[count+i for i in kept], kept+[0], strict=True):
            struct.pack_into('>I', expected, pos+8+4*at, value)
    check(removed and expected == b.b, 'unexpected support image')
    idx['index'](b)
    return removed


def negative(a, b, removed):
    pos = b.sec['.hash'][4]
    head = next(iter(dict(a.chains())))
    for at in (pos+8+4*head, pos+8+4*(b.word(pos)+removed[0]),
               b.ds[4]+16*removed[0]+4, b.ss[4]+b.sy[removed[0]][0],
               b.sec['.text'][4]):
        data = bytearray(b.b)
        data[at] ^= 1
        try:
            verify(a, Elf(bytes(data)))
        except ValueError as exc:
            check(str(exc) == 'unexpected support image', exc)
        else:
            raise ValueError(('accepted changed byte', at))


def measure(pair, streams):
    # Each stream is presented to this provider in isolation. Actual scope
    # can stop earlier. A matching name may also need a version check.
    counts = Counter()
    for name, names in streams.items():
        old, new = [list(probes['lookup']['walk'](e, names)) for e in pair]
        check(len(new) <= len(old), name)
        counts[name, 0] += len(old)
        counts[name, 1] += len(new)
    return counts


def audit(control, trial):
    x, y = map(manifest, (control, trial))
    check(x.keys() == y.keys() and all(x[k][1] == y[k][1] for k in x), 'package changed')
    check({k for k in x if x[k] != y[k]} == set(support['paths']), 'unexpected file changes')
    p = control/'tree'/program
    desktop = probes['stage']['Executable']((p/'soffice.bin').read_bytes())
    streams = probes['streams'](p, desktop)
    totals = Counter()
    deleted = 0
    for rel in support['paths']:
        a, b = [Elf((root/'tree'/rel).read_bytes()) for root in (control, trial)]
        removed = verify(a,b)
        negative(a,b,removed)
        deleted += len(removed)
        print(rel, len(removed), 'bypassed out of', sum(len(seq) for _,seq in a.chains()))
        # These two copies of SAL are never active together in a launch.
        if rel != program/'libuno_sal.so.3':
            totals.update(measure((a,b), streams))
    print('checked files', len(x), 'different', len(support['paths']), 'bypassed', deleted)
    for name in streams:
        before, after = totals[name,0], totals[name,1]
        check(0 < after < before, name)
        print(name, 'isolated provider comparisons', before, after)


def replay_priority(control):
    """Check the post-index pass without changing a file in the archive."""
    manifest(control)
    root = control/'tree'
    def groups(image):
        names = {}
        for _,chain in image.chains():
            for i in chain:
                names.setdefault(image.names[i],[]).append(i)
        return names
    changes = set()
    for rel,data in support['prioritize'](root):
        old = Elf((root/rel).read_bytes())
        new = Elf(data)
        check(rel not in changes and groups(old)==groups(new), ('lookup candidates',rel))
        check(old.names==new.names and [s[1:] for s in old.sy]==[s[1:] for s in new.sy],
              ('changed symbol identity',rel))
        if '.gnu.version_d' in old.sec and old.t != new.t:
            h = old.sec['.gnu.version_d']
            at = h[4]
            for j in range(h[7]):
                _,_,_,count,_,aux,step = old.unpack('HHHHIII',at)
                pos = at+aux
                for k in range(count):
                    off,advance = old.unpack('II',pos)
                    end = old.t.index(0,off)+1
                    check(old.t[off:end]==new.t[off:end], ('version spelling',rel,j,k))
                    pos += advance
                at += step
            check(old.bytes('.gnu.version_d')==new.bytes('.gnu.version_d'),rel)
            for delta,value in ((16,0),(20,len(old.t)),(24,1)):
                damaged = bytearray(old.b)
                struct.pack_into('>I',damaged,h[4]+delta,value)
                try:
                    Elf(bytes(damaged)).pinned()
                except ValueError:
                    continue
                raise ValueError(('accepted damaged version definition',rel,delta))
        changes.add(rel)
        print('prioritized',rel)
    check({rel for rel in support['paths'] if rel.name=='libuno_sal.so.3'} <= changes,
          'missing SAL variant')


def optional_providers(control, installed=None):
    """Check private provider edits in memory or against a later staged tree."""
    manifest(control)
    root = control/'tree'
    total = Counter()
    for rel, data in support['prepare'](root, support['optional']):
        before = Elf((root/rel).read_bytes())
        after = Elf(data)
        removed = verify(before, after)
        negative(before, after, removed)
        # Use the provider's own complete vocabulary, including misses.
        # No claim about runtime frequency or actual scope traversal.
        names = sorted(set(before.names)-{b''})
        counts = measure((before,after), {'names':names})
        total.update(counts)
        total['removed'] += len(removed)
        total['images'] += 1
        if installed is not None:
            actual = Elf((installed/rel).read_bytes())
            check(actual.names == after.names and actual.bytes('.hash') == after.bytes('.hash'),
                  ('provider index changed after installation',rel))
    check(total['images']==len(support['optional']) and
          total['names',0]>total['names',1], 'incomplete optional index')
    print('providers',total['images'],'imports bypassed',total['removed'],
          'isolated comparisons',total['names',0],total['names',1])


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--optional':
        optional_providers(Path(sys.argv[2]))
    elif len(sys.argv)==3 and sys.argv[1]=='--priority':
        replay_priority(Path(sys.argv[2]))
    else:
        audit(*map(Path, sys.argv[1:]))
