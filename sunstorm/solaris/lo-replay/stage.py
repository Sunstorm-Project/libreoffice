"""Copy the assembled install, normalizing cross-build paths without altering source files."""
from pathlib import Path
import shutil,struct,subprocess,re,sys
src=Path('/tmp/check/instdir')
dst=Path(sys.argv[1])
if dst.exists() or not dst.is_absolute() or src in dst.parents:raise SystemExit('Use a new absolute destination outside instdir')
shutil.copytree(src,dst,symlinks=True)
def inspect(p):
 return subprocess.check_output(['sparc-sun-solaris2.7-readelf','-Wd','--dyn-syms',str(p)],text=True)
def clean(info):
 return [s for s in info.splitlines() if '(RPATH)' not in s and '(RUNPATH)' not in s]
count=0
for p in sorted(dst.rglob('*')):
 if p.is_symlink() or not p.is_file():continue
 with p.open('rb') as f:head=f.read(52)
 if head[:4]!=b'\x7fELF':continue
 if head[4:6]!=b'\x01\x02' or head[18:20]!=b'\0\2':raise ValueError(p)
 b=bytearray(p.read_bytes())
 shoff=struct.unpack_from('>I',b,32)[0]
 size,n=struct.unpack_from('>HH',b,46)
 sections=[struct.unpack_from('>10I',b,shoff+i*size) for i in range(n)]
 changed=False
 for sec in sections:
  if sec[1]!=6:continue
  strings=sections[sec[6]]
  assert strings[1]==3
  for j in range(sec[4],sec[4]+sec[5],8):
   tag,offset=struct.unpack_from('>II',b,j)
   if tag==0:break
   if tag not in (15,29):continue
   i=strings[4]+offset
   end=b.index(0,i,strings[4]+strings[5])
   old=b[i:end].decode()
   if not any(x in old for x in ['/tmp/','/opt/cross','/opt/sysroot','/usr/local','/src/']):continue
   if p.parent!=dst/'program':raise ValueError((p,old))
   new=b'$ORIGIN'
   if end-i<len(new):raise ValueError((p,old))
   b[i:end]=new.ljust(end-i,b'\0')
   changed=True
 if changed:
  before=inspect(p)
  p.write_bytes(b)
  after=inspect(p)
  if clean(before)!=clean(after) or '[$ORIGIN]' not in after:raise ValueError(p)
  count+=1
print('Normalized',count,'target libraries in',dst)
