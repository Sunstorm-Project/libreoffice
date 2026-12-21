"""Count confirmed entries to staged SPARC client PLTs in a diagnostic trace."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
trace = runpy.run_path(str(here/'executed251.py'))
ops = runpy.run_path(str(here.parent/'media251/resident-calls251.py'))


def inspect(program, blocks):
    check = ops['check']
    _, targets = ops['inventory'](program)
    for lib, first, reopen, last in [('libsclo.so', 1, 9, 10), ('libswlo.so', 11, 20, 22),
                                     ('libsdlo.so', 23, 30, 31)]:
        path = program/lib
        e = ops['Elf'](path.read_bytes())
        address, _, text = trace['code'](path)
        bases = trace['infer'](blocks, address, text)
        table = e.sec['.plt']
        start, offset, size = table[3:6]
        entries = {at-4:target for at,_,target in ops['slots'](e, targets)}
        totals = Counter()
        phases = 0
        active = sum(1 << i for i in range(first,last+1))
        for pc,n,_,digest,count,mask in trace['records'](blocks):
            # Require both parts of the absolute jump plus its index.
            if n < 12 or not mask & active:
                continue
            options = []
            for base in bases:
                pos = pc-base-start+offset
                if (entries.get(pos) and pos+n <= offset+size and
                        trace['fingerprint'](e.b[pos:pos+n]) == digest):
                    options.append(pos)
            if len(options) == 1:
                totals[options[0]] += count
                phases |= mask & active
        check(phases & (1 << first) and phases & (1 << reopen),
              ('missing open or reopen call coverage', lib, hex(phases)))
        print(lib, len(totals), 'distinct matched entries', hex(phases))


if __name__ == '__main__':
    inspect(*map(Path, sys.argv[1:]))
