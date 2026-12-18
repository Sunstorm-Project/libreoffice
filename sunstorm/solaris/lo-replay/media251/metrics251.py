"""Summarize a completed uuencoded watch251 log from the private guest."""
from pathlib import Path
import runpy,sys
decode=runpy.run_path(str(Path(__file__).with_name('verify-saved.py')))['decode']
src,name,dest=sys.argv[1:]
lines=Path(src).read_bytes().splitlines()
i=max(i for i,s in enumerate(lines) if s.startswith(b'begin ') and s.endswith(b' '+name.encode()))
raw=b''.join(decode(s) for s in lines[i+1:lines.index(b'end',i)] if s)
header,*rows=raw.splitlines()
assert header==b'epoch rssKiB virtKiB brkKiB userMs sysMs minor major'
rows=[list(map(int,r.split())) for r in rows]
assert all(len(r)==8 for r in rows)
assert all(b[0]>=a[0] and b[-1]>=a[-1] for a,b in zip(rows,rows[1:]))
Path(dest).write_bytes(raw)
print(len(rows),'samples',rows[-1][0]-rows[0][0],'guest seconds')
print('sampled maxima', dict(zip(header.decode().split()[1:],list(map(max,zip(*rows)))[1:])))
