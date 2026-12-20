"""Compare control and candidate staged packages for the private chain pass."""
from pathlib import Path
import runpy,sys
from hashlib import sha256
ops=runpy.run_path(str(Path(__file__).with_name('lookup-priority251.py')))
a,b=map(Path,sys.argv[1:])
def manifest(root):
 return {p:h for h,p in (l.split('  ',1) for l in (root/'SHA256SUMS').read_text().splitlines())}
x,y=map(manifest,(a,b))
ops['check'](len(x)==3168 and x.keys()==y.keys(), 'unexpected package inventory')
for root, hashes in ((a,x),(b,y)):
 for rel, expected in hashes.items():
  ops['check'](sha256((root/'tree'/rel).read_bytes()).hexdigest()==expected, rel)
changed={p for p in x if x[p]!=y[p]}
ops['check'](changed=={'libreoffice/program/'+n for n in ops['targets'] if n!='libsdlo.so'}, changed)
clients=ops['clients'](a/'tree/libreoffice/program')
for p in sorted(changed):
 name=Path(p).name
 demand={s for c,refs in clients.items() for s,local,_ in refs if not local or c==name}
 old,new=(ops['Elf']((root/'tree'/p).read_bytes()) for root in (a,b))
 ops['verify'](old,new,demand)
 ops['check'](ops['generate'](new,demand).b==new.b, 'not idempotent')
 off=new.sec['.hash'][4]
 for pos in (off-1,off+8,off+8+4*new.word(off)):
  data=bytearray(new.b)
  data[pos]^=128
  try:ops['verify'](old,ops['Elf'](bytes(data)),demand)
  except ValueError:continue
  raise Exception((p,pos))
 print(name,'ok')
