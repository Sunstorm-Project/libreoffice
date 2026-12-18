"""Static conservative ELF32 SPARC audit. Reads source artifacts without modifying them."""
from pathlib import Path
import struct, csv, subprocess, tarfile, tempfile, hashlib
from collections import defaultdict
base=Path(__file__).resolve().parent
iso=base.parents[2]/'work/ss2-lab/release-251/sun-solaris-2.5.1-install-sparc.iso'
payload=base.parent/'desktop.tar.gz'
extra=base.parent/'media251/extra'
objects={}
aliases={}
versions=defaultdict(set)
required=defaultdict(set)
exports=defaultdict(set)
def parse(name,src,b):
    if b[:4]!=b'\x7fELF':return
    assert b[4:6]==b'\1\2' and b[18:20]==b'\0\2',name
    shoff=struct.unpack_from('>I',b,32)[0]
    size,count=struct.unpack_from('>HH',b,46)
    sh=[struct.unpack_from('>10I',b,shoff+i*size) for i in range(count)]
    needed=set(); imports=set(); weak=set(); defines=set()
    for h in sh:
        if h[1] not in (6,11,0x6ffffffd,0x6ffffffe):continue
        start=sh[h[6]][4]
        def string(n):return b[start+n:b.index(0,start+n)].decode('latin1')
        if h[1] in (0x6ffffffd,0x6ffffffe):
            pos=h[4]
            for _ in range(h[7]):
                if h[1]==0x6ffffffd:
                    *_,aux,nxt=struct.unpack_from('>HHHHIII',b,pos)
                    versions[name].add(string(struct.unpack_from('>I',b,pos+aux)[0]))
                else:
                    _,cnt,lib,aux,nxt=struct.unpack_from('>HHIII',b,pos)
                    a=pos+aux
                    for _ in range(cnt):
                        _,flags,_,v,delta=struct.unpack_from('>IHHII',b,a)
                        if not flags&2:required[(string(lib),string(v))].add(name)
                        a+=delta
                pos+=nxt
            continue
        for i in range(h[4],h[4]+h[5],h[9]):
            if h[1]==6:
                tag,value=struct.unpack_from('>II',b,i)
                if tag==1:needed.add(string(value))
                if tag==14:aliases[string(value)]=name
            else:
                n,_,_,info,visibility,idx=struct.unpack_from('>IIIBBH',b,i)
                if n==0 or info>>4==0:continue
                sym=string(n)
                if idx:
                    if visibility&3 not in (1,2):defines.add(sym)
                elif info>>4==2:weak.add(sym)
                else:imports.add(sym)
    assert name not in objects,name
    objects[name]=(src,needed,imports,defines,weak,hashlib.sha256(b).hexdigest())
    for sym in defines:exports[sym].add(name)

with tarfile.open(payload) as t:
    for f in t:
        if f.issym():aliases[Path(f.name).name]=Path(f.linkname).name
        if f.isfile():
            stream=t.extractfile(f)
            head=stream.read(4)
            if head==b'\x7fELF':parse(Path(f.name).name,'suite',head+stream.read())
import sys
assert sys.argv[1:] in ([], ['--combined'])
if sys.argv[1:]:
    base = base/'combined'
    base.mkdir(exist_ok=True)
for p in sorted(extra.glob('*.so.*')):
    if sys.argv[1:] and p.name=='libsolcompat.so.1':
        p=extra.parent/'combined'/p.name
    parse(p.name,'extra',p.read_bytes())
with tempfile.TemporaryDirectory() as d:
    prefix='export/exec/sparc.Solaris_2.5.1/'
    subprocess.run(['tar','-xf',str(iso),'-C',d,prefix+'lib/*.so.*',prefix+'openwin/lib/*.so.*'],check=True)
    for sub in ('lib','openwin/lib'):
        for p in sorted((Path(d)/prefix/sub).glob('*.so.*')):
            if p.is_symlink() or not p.is_file():continue
            parse(p.name,'251',p.read_bytes())
def resolve(dep):
    for _ in range(8):
        if dep in objects:return dep
        dep=aliases.get(dep,dep)
    return dep
def closure(roots):
    seen=set();stack=list(roots)
    while stack:
        n=resolve(stack.pop())
        if n in seen:continue
        seen.add(n)
        if n in objects:stack.extend(objects[n][1])
    return seen
def emit(name,rows):
    with (base/name).open('w',newline='') as f:csv.writer(f).writerows(rows)
emit('inventory.csv',[['object','origin','sha256','needed','strong_imports','weak_imports','exports']]+[[n,s,digest,' '.join(sorted(deps)),len(im),len(w),len(ex)] for n,(s,deps,im,ex,w,digest) in sorted(objects.items())])
for src in ['suite','extra','251']:print(src,sum(1 for v in objects.values() if v[0]==src))
for label,roots in [('launch',['soffice.bin']),('writer',['soffice.bin','libswlo.so','libvclplug_genlo.so']),('calc',['soffice.bin','libsclo.so','libvclplug_genlo.so']),('draw',['soffice.bin','libsdlo.so','libvclplug_genlo.so']),('all',[n for n,v in objects.items() if v[0]!='251'])]:
    scope=closure(roots)
    absent=scope-objects.keys()
    missing=defaultdict(set)
    print(label,len(scope),'absent',sorted(absent))
    for n in sorted(scope-absent):
        src,deps,im,*_=objects[n]
        if src=='251':continue
        for sym in im:
            if not exports[sym]&scope: missing[sym].add(n)
    emit(label+'.csv',[['symbol','consumers','providers_outside_closure']]+[[sym,' '.join(sorted(names)),' '.join(sorted(exports[sym]))] for sym,names in sorted(missing.items())])
    print('strong imports without provider in closure',len(missing),'without any provider',sum(not exports[s] for s in missing))
    if label=='all':
        print('no provider:',*sorted(s for s in missing if not exports[s]))
        for dep in sorted(absent):print(dep,'required by',*[n for n,v in objects.items() if dep in v[1]])

verrows=[]
for (dep,version),users in sorted(required.items()):
    apps=sorted(n for n in users if objects[n][0]!='251')
    p=resolve(dep)
    if apps and version not in versions[p]:
        state='missing' if p not in objects else ('unversioned' if not versions[p] else 'version not present')
        verrows.append([dep,version,state,len(apps),' '.join(apps)])
        print(dep,version,state,len(apps))
emit('versions.csv',[['provider','required','status','consumers','names']]+verrows)
