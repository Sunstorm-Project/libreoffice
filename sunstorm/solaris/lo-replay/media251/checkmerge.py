from pathlib import Path as P
import subprocess as sp
import collections
base=P('/tmp/desktop251-local')
import os
hide=os.environ.get('SST251_HIDE')=='1'
d=base/('depth8' if os.environ.get('SST251_DEPTH8')=='1' else 'hidden' if hide else 'merge')
if os.getenv('SST251_ORDER')=='1': d=base/'ordered'
native=os.getenv('SST251_NATIVE')=='1'
if native: d=base/('native-ordered' if os.getenv('SST251_ORDER')=='1' else 'native-hidden' if hide else 'native')
if os.getenv('SST251_PRIVATE_TYPES')=='1': d=base/'native-types'
members=(d/'members').read_text().splitlines()
def exports(path):
    data=sp.check_output(['readelf','--dyn-syms','-W',path],text=True)
    return {v[7]:(v[3],v[4]) for row in data.splitlines() if len(v:=row.split())>=8 and v[6]!='UND' and v[4] in ('WEAK','GLOBAL','UNIQUE')}
original={}
for n in members:
    p=base/('stream16' if n=='libcomphelper.so' else 'lib')/n
    original.update(exports(p))
new=exports(d/members[0])
missing=original.keys()-new.keys()
diff=[n for n in original.keys()&new.keys() if original[n][0]!=new[n][0]]
print(len(original),'distinct originals,',len(new),'merged,',len(missing),'missing,',len(diff),'type changes')
import re
def needed(p):
    return re.findall(r'NEEDED.*?\[(.*?)\]',sp.check_output(['readelf','-d',p],text=True))
seen=set()
def lookup(p):
    if p in seen or not p.exists():return
    seen.add(p)
    missing.difference_update(exports(p))
    for dep in needed(p):
        if dep not in members: lookup(base/'lib'/dep)
lookup(d/members[0])
if hide:
    expected={n.strip().rstrip(';') for n in (d/'private.map' if native else base/'merge/private.map').read_text().splitlines()[1:-1]}
    assert expected <= missing
    print('intentionally hidden',len(expected))
print(len(missing),'without a replacement provider')
consumers={}
for p in (base/'lib').glob('*'):
    if p.name in members or not re.search(r'(\.so(\.\d+)*|soffice.bin)$',p.name): continue
    if native and p.name=="libcuilo.so": p=P("/out/media251/cde-cui.so")
    if native and p.name=="libvclplug_genlo.so": p=P("/out/media251/native-gen.so")
    rows=sp.check_output(['readelf','--dyn-syms','-W',p],text=True).splitlines()
    refs={v[7] for line in rows if len(v:=line.split())>=8 and v[6]=='UND'}
    if refs&missing:consumers[p.name]=sorted(refs&missing)
print('unresolved consumers',consumers)
for n in sorted(missing)[:3]:print(n[:100])
if consumers or diff or any(not n.startswith('_Z') for n in missing):raise SystemExit(1)
