"""Two-stage private package trial. Inventory on host, relink in the cross build."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse, os, re, runpy, subprocess as sp, tempfile

modules=('libswlo.so','libsclo.so','libsdlo.so')
def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def inventory(root,out):
    symbols=runpy.run_path(str(Path(__file__).with_name('private-data251.py')))['symbols']
    program=root/'libreoffice/program'
    counts=Counter()
    for path in root.rglob('*'):
        if path.is_file():
            counts.update({n for n,*_ in symbols(path)})
    out.mkdir()
    for name in modules:
        path=program/name
        # Only strong C++ functions. Preserve factories, weak definitions,
        # RTTI, vtables and every name present in another package ELF.
        names=sorted(n for n,info,vis,idx in symbols(path)
                     if info==18 and not vis and idx and counts[n]==1
                     and re.fullmatch('_Z[A-Za-z0-9_]+',n))
        if not names:
            raise ValueError(name)
        (out/(name+'.names')).write_text('\n'.join(names)+'\n')
        (out/(name+'.sha')).write_text(digest(path)+'\n')
        print(name,len(names))

def contract(path):
    def read(option):
        return sp.check_output(['readelf','-W',option,path],text=True).splitlines()
    deps=[l.strip() for l in read('-d') if '(NEEDED)' in l or '(SONAME)' in l]
    syms=Counter()
    for line in read('--dyn-syms'):
        v=line.split()
        if len(v)>=8 and v[0].endswith(':') and v[4] in ('GLOBAL','WEAK'):
            syms[v[7],v[3],v[4],v[5],v[6]=='UND',v[2] if v[3]=='OBJECT' else '']+=1
    if not deps or not syms:
        raise ValueError(path)
    return deps,syms

def link(plan,formatter):
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
    import desktop251 as d
    out=Path(tempfile.mkdtemp(prefix='modules251.'))
    print(out,flush=True)
    d.logs=out
    flags,start=d.flags,d.start
    recipes=[(d.root/'info','writer.map',d.m/'info251.list'),
             (formatter,'calc.map',formatter/'objects.list'),
             (d.root/'preview-demand','preview.map',d.m/'preview-demand251.list')]
    for name,(base,script,objects) in zip(modules,recipes):
        wanted=(plan/(name+'.sha')).read_text().strip()
        if digest(base/name)!=wanted:
            raise ValueError('staged library mismatch '+name)
        names=(plan/(name+'.names')).read_text().splitlines()
        if not names or not all(re.fullmatch('_Z[A-Za-z0-9_]+',n) for n in names):
            raise ValueError(name)
        d.start=[*start,base/'hint.o']
        d.liblists[name]=objects
        version=out/(name+'.map')
        d.flags=[*flags,'-Wl,--version-script='+str(version)]
        original=(base/script).read_text()
        for mode in ('control','private'):
            dest=out/mode
            version.write_text(original if mode=='control' else
                               original.replace('local:', 'local: '+'; '.join(names)+';'))
            if d.link(name,dest):
                raise RuntimeError((out/name).read_text()[-500:])
            sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',dest/name],check=True)
            if mode=='control' and digest(dest/name)!=wanted:
                raise ValueError('control mismatch '+name)
        deps,expected=contract(base/name)
        for n in names:
            expected[n,'FUNC','GLOBAL','DEFAULT',False,'']-=1
        got,actual=contract(dest/name)
        if deps!=got or any((expected-actual).values()) or any((actual-expected).values()):
            raise ValueError((name,deps==got,(expected-actual).most_common(3),(actual-expected).most_common(3)))
        print(name,len(names),(base/name).stat().st_size,(dest/name).stat().st_size,flush=True)

def verify(root,replacements):
    # Rescan the real inputs so a stale export list cannot validate a new build.
    symbols=runpy.run_path(str(Path(__file__).with_name('private-data251.py')))['symbols']
    originals={root/'libreoffice/program'/n for n in modules}
    outside=set()
    for path in root.rglob('*'):
        if path.is_file() and path not in originals:
            outside.update(n for n,*_ in symbols(path))
    peers={p:{n for n,*_ in symbols(p)} for p in originals}
    for path in sorted(originals):
        before=Counter(symbols(path))
        after=Counter(symbols(replacements/path.name))
        removed=before-after
        if not removed or after-before:
            raise ValueError(path)
        for (name,info,vis,idx) in removed:
            if info!=18 or vis or not idx or name in outside:
                raise ValueError((path,name))
            for other in originals-{path}:
                if name in peers[other]:
                    raise ValueError((path,other,name))
        print(path.name,len(removed),'package-private C++ functions')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('inventory','link','verify'))
    p.add_argument('source',type=Path)
    p.add_argument('target',type=Path)
    a=p.parse_args()
    dict(inventory=inventory,link=link,verify=verify)[a.action](a.source.resolve(),a.target.resolve())
