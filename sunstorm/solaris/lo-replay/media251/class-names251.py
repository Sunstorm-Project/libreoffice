# SPDX-License-Identifier: MPL-2.0
"""Transfer only the relative string order outside the new lookup prefix."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
names = runpy.run_path(str(here/'desktop-names251.py'))
abi = runpy.run_path(str(here/'check-class-runtime251.py'))
check, probes = names['check'], names['probes']


def transfer(reference, order, program, out):
    old, new = (abi['Executable']((p/'soffice.bin').read_bytes()) for p in (reference,program))
    lines = order.read_text().splitlines()
    sequence = [int(s) for s in lines[2:]]
    check(sha256(old.b).hexdigest() == lines[1] and sorted(sequence) == list(range(len(old.names))),
          'wrong desktop layout reference')
    check(Counter(new.names) == Counter(old.names)+Counter(abi['objects']-abi['tables']),
          'unmatched desktop name set')
    runs = probes['streams'](program,new)
    limit = names['prefix'](new,runs)
    tail = {new.names[i]:i for i in range(limit,len(new.names))}
    check(len(tail) == len(new.names)-limit, 'ambiguous desktop name')
    indices = list(range(limit))
    for i in sequence:
        key = old.names[i]
        if key in tail:
            indices.append(tail.pop(key))
    indices.extend(tail.values())
    result = names['apply'](new,indices,limit)
    with out.open('x') as stream:
        print(sha256(new.b).hexdigest(),sha256(result.b).hexdigest(),*indices,sep='\n',file=stream)
    check(names['place'](new,runs,out).b == result.b, 'unmatched layout replay')
    print(limit,'protected names,',len(indices)-limit,'tail entries')


if __name__ == '__main__':
    transfer(*map(Path,sys.argv[1:]))
