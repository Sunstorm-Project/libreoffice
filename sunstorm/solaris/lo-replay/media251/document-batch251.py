# SPDX-License-Identifier: MPL-2.0
"""Rebuild configuration, file and storage overlays together against package 508."""
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here/'document-link251.py'))
runtime = runpy.run_path(str(here/'shared-unwind251.py'))
audit = runpy.run_path(str(here/'check-program251.py'))
Image, require = audit['Image'], audit['require']
Elf = runpy.run_path(str(here/'check-readonly-frames251.py'))['Elf']
modes = ('control', 'unwind', 'shared')
config, storage, files = 'libconfigmgrlo.so', 'libxstor.so', 'libucpfile1.so'
filters = 'libfilterconfiglo.so'
active = (config, storage, files, filters)
demand = runpy.run_path(str(here/'locale-demand251.py'))
pool = demand['pool']
relinked = (config,storage,pool,filters)
documents = Path('runtime/documents')
locale_paths = {documents/'shared'/name for name in demand['providers']}
provider = Path('runtime/standard/shared')
service = Path('runtime/services/shared')
pins = {
    'inputs508.sha256':'19611408387b420736591638333b688fc421ab1c9bad2a169144b62b440e6cbf',
    'build508/SHA256SUMS':'444ba5587e233466cf27d229875eefb73e8485c61fc760799960eed03e22440d',
}


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def members():
    yield provider/'libstdc++.so.6'
    yield service/files
    for name in recipe['docs']:
        for mode in modes:
            yield documents/mode/name
    for name in recipe['ordered']:
        yield documents/'ordered'/name
    for name in relinked:
        yield Path('libraries')/name


def reference(root, dest=None):
    # Run the same checks before and after transfer. Only copy reviewed
    # inputs. Never use the linked UCP service as its own ordered baseline.
    if dest:
        dest.mkdir()
    def check(rel, expected, out):
        source = root/rel
        require(not source.is_symlink() and digest(source)==expected, ('reference', source))
        if dest:
            target = dest/out
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source,target)
    for rel,h in pins.items():
        check(rel,h,rel)
    def hashes(rel):
        return {key:h for h,key in (s.split('  ',1) for s in (root/rel).read_text().splitlines())}
    inputs = hashes('inputs508.sha256')
    shipped = hashes('build508/SHA256SUMS')
    key = Path('libreoffice/share/registry/main.xcd')
    check(Path('build508/tree')/key if dest else Path('main.xcd'),shipped[str(key)],Path('main.xcd'))
    for member in members():
        rel = Path('inputs508')/member
        check(rel,inputs[str(rel)],rel)
    for name in sorted(set(recipe['docs']) | set(recipe['ordered'])):
        key = Path('libreoffice/program')/name
        rel = Path('program')/name
        check(Path('build508/tree')/key if dest else rel,shipped[str(key)],rel)
    if dest:
        return reference(dest)
    source = root/'inputs508'
    require(runtime['alias'] in Image(source/provider/'libstdc++.so.6').defs,'exception provider')
    for name in relinked:
        require(digest(source/'libraries'/name)==digest(source/documents/'control'/name),name)
    runtime['verify_services'](source/documents,Image,require,recipe['docs'])
    recipe['verify'](source/documents,root/'program')
    print('verified package 508 document references',flush=True)


def interface(old,new,changed):
    a,b = Elf(old.read_bytes()), Elf(new.read_bytes())
    require(runtime['contract'](a)==runtime['contract'](b),('document ABI',old,new))
    left,right = Image(old),Image(new)
    for attr in ('needed','defs','refs','weak_refs'):
        x,y = getattr(left,attr),getattr(right,attr)
        # Removing the mapper deque removes this pool's last memmove
        # reference. Break iterators also read the configured language ID
        # from the existing language provider before reusing system keys.
        if changed and old.name==new.name==pool and attr=='refs':
            system = runpy.run_path(str(here/'break-key251.py'))['system']
            require(x-y=={'memmove'} and y-x=={system}, ('locale imports',old,new,x-y,y-x))
        else:
            require(x==y,('document interface',attr,old,new,x-y,y-x))
    if changed:
        require(a.bytes('.text')!=b.bytes('.text'),('stale document code',new))


def collect(ref,linked,dest):
    source = ref/'inputs508'
    runtime['verify_services'](linked,Image,require,relinked)
    changes = {}
    for name in active:
        if name==files:
            prior = source/service/name
            interface(prior,linked/'baseline'/name,True)
        else:
            prior = linked/'shared'/name
            for mode in modes:
                rel = documents/mode/name
                interface(source/rel,linked/mode/name,True)
                changes[rel] = linked/mode/name
            changes[Path('libraries')/name] = linked/'control'/name
        rel = documents/'ordered'/name
        placed = linked/'ordered'/name
        interface(source/rel,placed,True)
        interface(prior,placed,False)
        changes[rel] = placed
        # Print proposed pins for review. Never change the staging gate.
        print('review document pair',name,sha256(prior.read_bytes()+placed.read_bytes()).hexdigest())
    for mode in modes:
        rel = documents/mode/pool
        interface(source/rel,linked/mode/pool,True)
        changes[rel] = linked/mode/pool
    changes[Path('libraries')/pool] = linked/'control'/pool
    for key in locale_paths:
        changes[key] = linked/'shared'/key.name
    require(len(changes)==28,'document batch coverage')
    dest.mkdir()
    with (dest/'SHA256SUMS').open('x') as out:
        for rel,path in sorted(changes.items()):
            target = dest/rel
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(path,target)
            require(digest(path)==digest(target),rel)
            print(digest(target),rel,sep='  ',file=out)


def build(ref,out,base,package,locale):
    reference(ref)
    out.mkdir()
    subprocess.run(['bash',here/'config-node-build251.sh',base,out/'config','config-leaves',ref/'main.xcd'],check=True)
    sys.path.insert(0,str(here))
    recipe['build'](out/'linked',ref/'inputs508'/provider,out/'config',None,package,locale,
                    overlays_only=True)
    collect(ref,out/'linked',out/'changes')


if __name__=='__main__':
    action, *args = sys.argv[1:]
    {'select':reference,'build':build}[action](*(Path(p).resolve() for p in args))
