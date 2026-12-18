import shlex,subprocess as sp,re
from pathlib import Path
out=Path(__file__).resolve().parent
t=Path('/tmp/check/workdir/UnpackedTarball/nss')
u=Path('/tmp/lo-sdk251/usr/lib')
c=out.parent/'combined'
pre='sparc-sun-solaris2.7-'
cc=pre+'gcc'
def crt(name):return sp.check_output([cc,'-print-file-name='+name+'.o'],text=True).strip()
begin=[crt('crti'),crt('crtbeginS')]
end=[crt('crtendS'),crt('crtn')]
flags=(out.parent/'mutex/wrap.flags').read_text().split()
files=['nspr4','plc4','plds4','nssutil3','sqlite3','freebl3','nss3','nssckbi','nssdbm3','softokn3','smime3','ssl3']
recipe=out/'link.inputs'
if not recipe.exists():
 with recipe.open('w') as w:
  for line in open('/tmp/tmp.f9cDIXVP9D/build.log'):
   if line.startswith(cc+' ') and ' -shared ' in line and ' -o ' in line and Path(shlex.split(line.split(' -o ')[1])[0]).name in ['lib'+f+'.so' for f in files]:w.write(line)
def symbols(f):
 return sorted(tuple(l.split()[1:]) for l in sp.check_output([pre+'nm','-D','--defined-only',f],text=True).splitlines())
for name in files:
 f='lib'+name+'.so'
 print(f,flush=True)
 lines=[shlex.split(l) for l in recipe.read_text().splitlines() if Path(shlex.split(l.split(' -o ')[1])[0]).name==f]
 assert len(lines)==1
 a=lines[0]
 rel=a[a.index('-o')+1]
 base,=[p for p in t.glob('*/**/'+rel) if 'dist' not in p.parts]
 cwd=base.parents[len(Path(rel).parts)-1]
 args=[cc,'-nostdlib','-mcpu=v7','-shared','-Wl,-soname,'+f+',-z,defs,-z,combreloc','-o',out/f,*begin,*flags,'-L'+str(out),'-L'+str(u),f'-Wl,-rpath-link,{out}:{c}:{u}']
 for item in a:
  if item=="out/sqlite3.o": item=str(out/"sqlite251.o")
  if item.startswith('-Wl,--version-script') or item.startswith('-Wl,-Bsymbolic') or item.endswith('.o'):args.append(item)
  if item.endswith('.a'):
   arch,=(t/'nss/lib').rglob(Path(item).name)
   args.append(arch)
  if item.startswith('-l'):args.append('-lposix4' if item=='-lrt' else item)
 args+=[c/'libsolcompat.so.1','-lthread','-lc','-lgcc',*end]
 sp.run(args,cwd=cwd,check=True)
 a1=symbols(Path('/tmp/check/instdir/program')/f)
 a2=symbols(out/f)
 if a1!=a2:raise ValueError((set(a1)-set(a2),set(a2)-set(a1)))
 dyn=sp.check_output([pre+'readelf','-d',out/f],text=True)
 ver=sp.check_output([pre+'readelf','-V',out/f],text=True)
 (out/(f+'.audit')).write_text(dyn+ver)
 assert not re.search('librt[.]|TEXTREL|RPATH|RUNPATH',dyn)
 assert not re.search('SUNW_|SYSVABI_|SISCD_|SUNWprivate',ver)
 print(len(a1),'matching exports')
