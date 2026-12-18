"""Report executable format, embedded build paths, and unresolved target libraries."""
from pathlib import Path
import re,subprocess,sys
target=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/check/instdir')
sdk=Path('/opt/sysroot-build')
roots=[target/'program',*(sdk/p for p in ('usr/lib','usr/openwin/lib','opt/sst/lib','lib'))]
for runtime in ('libgcc_s.so.1','libstdc++.so.6'):
 path=Path(subprocess.check_output(['sparc-sun-solaris2.7-g++','-print-file-name='+runtime],text=True).strip())
 if path.exists():roots.append(path.parent)
bad=set()
deps=set()
count=size=0
for p in sorted(target.rglob('*')):
 if p.is_symlink() or not p.is_file():continue
 with p.open('rb') as f:
  if f.read(4)!=b'\x7fELF':continue
 count+=1
 size+=p.stat().st_size
 info=subprocess.check_output(['sparc-sun-solaris2.7-readelf','-hd',p],text=True)
 name=p.relative_to(target)
 if not all(s in info for s in ('ELF32','big endian')) or not re.search(r'Machine:\s+Sparc\s*$',info,re.M):
  bad.add(str(name)+' unexpected machine or data format')
 for field,value in re.findall(r'\((NEEDED|RPATH|RUNPATH)\).*?\[(.*?)\]',info):
  if field!='NEEDED':
   if any(x in value for x in ('/src','/tmp','/opt/sysroot','/opt/cross','/usr/local')):bad.add(str(name)+' '+value)
  elif not (p.parent/value).exists():
   deps.add(value)
   if not any((d/value).exists() for d in roots):bad.add(str(name)+' needs '+value)
 print(name,p.stat().st_size)
print('ELF count',count,'disk bytes',size)
print('Dependencies outside immediate directory',*sorted(deps))
for issue in sorted(bad):print('REVIEW',issue)
sys.exit(int(bool(bad) or not count))
