"""Cut a QEMU trace at the first complete Writer capture for one isolated boot."""
from pathlib import Path
import collections,subprocess,sys
vm,iso=map(Path,sys.argv[1:3])
assert 'ram_MiB=16' in (vm/'test-mode.txt').read_text()
rows=[line.split() for line in (vm/'checkpoints.txt').read_text().splitlines()]
i=next(i for i,r in enumerate(rows) if int(r[3])>202000 and int(r[4])>450)
assert i and (vm/'candidate.png').exists()
subprocess.run([sys.executable,'writer-palette.py',vm/'candidate.png'],check=True)
count=int(rows[i][2])
with (vm/'dep.log').open('rb') as f: raw=f.read(count)
assert len(raw)==count and raw.endswith(b'\n')
trace=vm/'paint.log'
trace.write_bytes(raw)
sizes=collections.Counter()
ops=collections.Counter()
ends=collections.Counter()
for line in raw.splitlines():
    r=line.split()
    if not r or r[0]!=b'blk_co_preadv':continue
    dev=r[2].decode()
    ops[dev]+=1
    sizes[dev]+=int(r[8])
    ends[dev]=max(ends[dev],int(r[6])+int(r[8]))
cd,=[d for d in ends if ends[d]<=iso.stat().st_size]
disk,=[d for d in ends if d!=cd]
print('observed seconds',rows[i-1][1],rows[i][1],flush=True)
for name,d in [('image',cd),('system',disk)]:
    print(name,d,sizes[d],'bytes',ops[d],'requests',flush=True)
subprocess.run([sys.executable,'../media251/readmap.py',iso,trace,cd],check=True)
