from collections import Counter
from pathlib import Path
import sys
lines=Path(sys.argv[1]).read_text().splitlines()
assert 'mapcode=0' in lines,lines[-3:]
i=next(i for i,l in enumerate(lines) if l.startswith('rss '))
rss=int(lines[i].split()[1])
byfile=Counter()
bytype=Counter()
for line in lines[i+1:lines.index('mapcode=0')]:
    if line.startswith('corebits '): continue
    name,flags,size=line.split()
    flags=int(flags,16)
    byfile[name]+=int(size)
    bytype[name if name in ('heap','stack','unnamed') else 'writable' if flags&2 else 'executable' if flags&1 else 'readonly']+=int(size)
print('KiB RSS',rss,'mapped',sum(byfile.values()))
print(bytype)
print(byfile.most_common(12))
