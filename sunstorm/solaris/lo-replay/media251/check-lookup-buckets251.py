"""Compare final staged SysV chains with the unmodified, indexed control."""
from pathlib import Path
import runpy
import struct
import sys

m = runpy.run_path(str(Path(__file__).with_name('lookup-buckets251.py')))
Elf, ops, check = m['Elf'], m['ops'], m['check']
core, apps = m['core'], m['apps']
left, right = map(Path, sys.argv[1:])
images = {n: Elf((left/n).read_bytes()) for n in (core,*apps)}
before = images[core]
after = Elf((right/core).read_bytes())
for name in apps:
    check(images[name].b == (right/name).read_bytes(), name)
callers = list(images.values())
m['verify'](before, after, callers)
off, count, edits = m['plan'](before, callers)
chains = [dict(e.chains()) for e in (before,after)]


def trace(which, text):
    result = []
    for i in chains[which].get(ops['bucket'](text, count), ()):
        result.append(i)
        if before.names[i] == text and before.sy[i][-1]:
            break
    return result


for text in set(before.names):
    a,b = ([i for i in c.get(ops['bucket'](text,count),()) if before.names[i]==text]
           for c in chains)
    check(a == b, 'version or binding order changed')
for caller in callers:
    for i in caller.now:
        text = caller.names[i]
        check(trace(0,text) == trace(1,text), 'eager lookup changed')
    for i in caller.plt:
        text = caller.names[i]
        a, b = trace(0,text), trace(1,text)
        check([i for i in a if i in set(b)] == b, 'extra or reordered probe')
        if a and before.names[a[-1]] == text and before.sy[a[-1]][-1]:
            check(b and a[-1] == b[-1], 'different target')
        else:
            check(a == b, 'different unresolved lookup')

key = next(iter(edits))
for pos in (off+8+4*key, off+8+4*(count+edits[key][0]), off+8+4*count,
            after.ss[4]+1, after.ds[4]+20):
    data = bytearray(after.b)
    struct.pack_into('>I', data, pos, after.word(pos)^1)
    try:
        m['verify'](before, Elf(bytes(data)), callers)
    except ValueError:
        continue
    raise ValueError(('corrupt image accepted',pos))
print(len(before.sy), 'symbols,',len(edits),'changed buckets, five negative cases passed')
