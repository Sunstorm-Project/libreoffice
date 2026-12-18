import subprocess as sp, csv
from pathlib import Path
def scan(objects):
    defs=set()
    refs=set()
    for line in sp.check_output(['sparc-sun-solaris2.7-nm','-g',*objects],text=True).splitlines():
        v=line.split()
        if len(v)==3:defs.add(v[-1])
        elif len(v)==2 and v[0]=='U':refs.add(v[-1])
    return defs,refs-defs
new=Path('planned.list').read_text().split()
old=Path('/tmp/check/workdir/LinkTarget/Library/libvclplug_genlo.so.objectlist').read_text().split()
assert len(old)==len(new) and sum(a!=b for a,b in zip(old,new))==6
assert all(Path(o).is_absolute() and Path(o).is_file() for o in new)
od,ou=scan(old)
nd,nu=scan(new)
missing={r['symbol'] for r in csv.DictReader(open('/out/abi251/writer.csv')) if 'libvclplug_genlo.so' in r['consumers']}
print('count',len(new),'replaced',6,'missing table',len(missing))
print('removed', *sorted(ou-nu))
print('added',*sorted(nu-ou))
supplemental={'XInitImage':'/out/media251/ximage/libx251.so','nanosleep':'/tmp/lo-sdk251/usr/lib/libposix4.so.1'}
for symbol,path in supplemental.items():
    assert any(l.split()[-1:]==[symbol] and ' UND ' not in l for l in sp.check_output(['readelf','--dyn-syms','-W',path],text=True).splitlines())
missing-=supplemental.keys()
print('unresolved',*sorted(nu&missing))
print('former definitions now imported',*(od&nu))
assert not (od&nu) and not (nu&missing) and missing<=ou
assert {'XKeycodeToKeysym','XGetAtomName','XLookupString'}<=nu
x11=Path('/tmp/lo-sdk251/usr/openwin/lib/libX11.so.4')
native={line.split()[-1] for line in sp.check_output(['readelf','--dyn-syms','-W',x11],text=True).splitlines() if len(line.split())==8 and ' UND ' not in line}
assert {'XKeycodeToKeysym','XGetAtomName','XLookupString'}<=native
