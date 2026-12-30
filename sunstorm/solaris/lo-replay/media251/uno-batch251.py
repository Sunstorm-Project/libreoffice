# SPDX-License-Identifier: MPL-2.0
"""Build both sides of the SS2 UNO runtime and export a verified input overlay."""
import argparse
from hashlib import sha256
from inspect import signature
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
shared = runpy.run_path(str(here/'shared-unwind251.py'))
audit = runpy.run_path(str(here/'check-program251.py'))
require, Image = audit['require'], audit['Image']
Elf = runpy.run_path(str(here/'check-readonly-frames251.py'))['Elf']
idl = 'libunoidllo.so'
cppu = 'libuno_cppu.so.3'
helper = 'libuno_cppuhelpergcc3.so.3'
modes = ('control', 'unwind', 'shared')
groups = {'services':cppu, 'registry':helper}
prior = {
    'inputs508.sha256': '19611408387b420736591638333b688fc421ab1c9bad2a169144b62b440e6cbf',
    'build508/SHA256SUMS': '444ba5587e233466cf27d229875eefb73e8485c61fc760799960eed03e22440d',
    'type-directory251.inc': '1476b48595187355584e54bc13ee74c3a4c238daba9ecf7be119058265ea8472',
}
xml = ('services.rdb','services/services.rdb')
program = Path('libreoffice/program')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def package_inputs(manifest):
    # The pinned receipt covers both the package inputs and the sibling SDK.
    require(digest(manifest)==prior['inputs508.sha256'], 'wrong package 508 input manifest')
    result = {}
    for line in manifest.read_text().splitlines():
        value, name = line.split('  ',1)
        if name.startswith('toolchain/'):
            continue
        key = Path(name).relative_to('inputs508')
        require(key not in result, ('duplicate package input',key))
        result[key] = value
    return result


def inputs():
    yield 'runtime/standard/shared/libstdc++.so.6'
    yield 'base/libreoffice/program/'+cppu
    yield 'libraries/'+helper
    for group,name in groups.items():
        yield f'runtime/{group}/baseline/{name}'
        for mode in modes:
            for lib in (shared['registry'] if group == 'registry' else [name]):
                yield f'runtime/{group}/{mode}/{lib}'


def select(root, previous, dest):
    # Carry only the inputs used by these links across the builder boundary.
    # The raw base registry still has providers removed by package staging.
    dest.mkdir()
    for rel in prior:
        path = previous/rel if rel.endswith('.inc') else root/rel
        require(digest(path)==prior[rel], ('wrong UNO reference',path))
        (dest/rel).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(path,dest/rel)
    for rel in inputs():
        require(not (root/'inputs508'/rel).is_symlink(),rel)
        target = dest/'inputs508'/rel
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(root/'inputs508'/rel,target)
    for name in (*xml,'types.rdb','types/offapi.rdb',cppu,helper):
        target = dest/'program'/name
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(root/'build508/tree'/program/name,target)
    validate(dest)


def validate(ref):
    for rel,h in prior.items():
        require(digest(ref/rel)==h, ('changed reference',rel))
    def hashes(path):
        return {name:h for h,name in (line.split('  ',1) for line in path.read_text().splitlines())}
    stock = package_inputs(ref/'inputs508.sha256')
    shipped = hashes(ref/'build508/SHA256SUMS')
    for rel in inputs():
        require(digest(ref/'inputs508'/rel)==stock[Path(rel)],rel)
    for name in (*xml,'types.rdb','types/offapi.rdb',cppu,helper):
        require(digest(ref/'program'/name)==shipped[str(program/name)],name)
    root = ref/'inputs508'
    require(shared['alias'] in Image(root/'runtime/standard/shared/libstdc++.so.6').defs,
            'wrong exception provider')
    for group,name in groups.items():
        links = root/'runtime'/group
        source = root/'libraries' if group=='registry' else root/'base'/program
        require(digest(source/name)==digest(links/'baseline'/name),('stock link',name))
        shared['verify_services'](links,Image,require,[name])
        check_text(links/'shared'/name,ref/'program'/name)


def check_text(link, staged):
    require(Elf(link.read_bytes()).bytes('.text')==Elf(staged.read_bytes()).bytes('.text'),
            ('wrong staged UNO code',staged))


def compare(old, new, changed, *, observer=False):
    before, after = old.read_bytes(), new.read_bytes()
    if not changed:
        require(before==after, ('unexpected link change',new))
        return
    left, right = Elf(before), Elf(after)
    require(left.bytes('.text')!=right.bytes('.text'), ('stale UNO code',new))
    require(shared['contract'](left)==shared['contract'](right), ('UNO ABI',new))
    a,b = Image(old), Image(new)
    for attr in ('needed','refs','weak_refs','defs'):
        x,y = getattr(a,attr),getattr(b,attr)
        if observer and attr == 'refs':
            require(old.name == new.name == helper and b'uno251 end %u' in after,
                    'expected instrumented registry helper')
            shared['observer_imports'](x,y,require)
        else:
            require(x==y, ('review UNO interface',new,attr,x-y,y-x))


def collect(ref, out, dest):
    validate(ref)
    # Keep the two stock links. The three service variants must all
    # contain new code and every unrelated registry provider must match.
    compare(ref/'inputs508/runtime/registry/control'/idl,out/'registry/baseline'/idl,False)
    changes = {Path('libraries')/idl:out/'registry/control'/idl}
    for group,name in groups.items():
        old = ref/'inputs508/runtime'/group
        new = out/group
        compare(old/'baseline'/name,new/'baseline'/name,False)
        for mode in ('baseline',*modes):
            if group=='services':
                compare(old/mode/name,out/'prior'/mode/name,False)
            if mode=='baseline':
                continue
            if group=='registry':
                for lib in shared['registry']:
                    if lib!=name:
                        compare(old/mode/lib,new/mode/lib,lib==idl)
                        if lib==idl:
                            changes[Path('runtime')/group/mode/lib] = new/mode/lib
            compare(old/mode/name,new/mode/name,True,
                    observer=name==helper and (here.parent.parent/'trace-services251').is_file())
            changes[Path('runtime')/group/mode/name] = new/mode/name
        shared['verify_services'](new,Image,require,[name,idl] if group=='registry' else [name])
    # Check the table bytes in the actual link before exporting any files.
    bank = runpy.run_path(str(here/'service-bank251.py'))
    check = out/'installed'
    for name in xml:
        require(digest(check/name)==digest(ref/'program'/name),name)
    compare(check/helper,out/'registry/shared'/helper,False)
    bank['verify'](check,check_peers=True)
    require((b'uno251 end %u' in (check/helper).read_bytes()) ==
            (here.parent.parent/'trace-services251').is_file(), 'service trace build mismatch')
    dest.mkdir()
    with (dest/'SHA256SUMS').open('x') as manifest:
        for rel,path in sorted(changes.items()):
            target = dest/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,target)
            print(digest(target),rel,sep='  ',file=manifest)
    # Report the proposed four-link pin. The build must not approve its
    # own new digest or overwrite the reviewed recipe.
    print('registry review',sha256(b''.join((out/'registry'/mode/helper).read_bytes()
                                          for mode in ('baseline',*modes))).hexdigest())


def directory(registry, exe):
    tables = runpy.run_path(str(here/'registry-layout251.py'))['directories']
    keys = set()
    for file in ('types.rdb','types/offapi.rdb'):
        data = (registry/file).read_bytes()
        for path,(_,entries) in tables(data).items():
            keys.update(b'.'.join((*path,name)) for name,_,at in entries if data[at])
    require(len(keys)==4315, ('review UNO type inventory',len(keys)))
    require(not exe.exists(), ('existing directory test',exe))
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all',here/'check-type-directory251.cxx',
                    '-o',exe],check=True)
    subprocess.run([exe],input=b'\n'.join(sorted(keys))+b'\n',check=True)


def staged(ref, overlay, tree, *, providers=None):
    validate(ref)
    expected = {f'runtime/{group}/{mode}/{name}'
                for group,name in groups.items() for mode in modes}
    expected.update(f'runtime/registry/{mode}/{idl}' for mode in modes)
    expected.add(f'libraries/{idl}')
    hashes = (overlay/'SHA256SUMS').read_text().splitlines()
    require(len(hashes)==len(expected) and
            hashes==[digest(overlay/p)+'  '+p for p in sorted(expected)], 'UNO overlay manifest')
    for key in sorted(expected):
        if key=='libraries/'+idl:
            compare(overlay/'runtime/registry/control'/idl,overlay/key,False)
        else:
            compare(ref/'inputs508'/key,overlay/key,True,
                    observer=Path(key).name==helper and (ref.parent/'trace-services251').is_file())
    shared['verify_services'](overlay/'runtime/registry',Image,require,[idl])
    check_text(overlay/'runtime/registry/shared'/idl,tree/program/idl)
    for group,name in groups.items():
        links = overlay/'runtime'/group
        shared['verify_services'](links,Image,require,[name])
        if providers and name==helper:
            links = providers.bundle/'links'
        check_text(links/'shared'/name,tree/program/name)
    for name in xml:
        if providers and name=='services/services.rdb':
            compare(providers.source/name,tree/program/name,False)
        else:
            compare(ref/'program'/name,tree/program/name,False)
    runpy.run_path(str(here/'service-bank251.py'))['verify'](tree/program)


def build(ref, out, reader, manager, commands, service, bases, previous):
    validate(ref)
    out.mkdir()
    runtime = ref/'inputs508/runtime/standard/shared'
    stock = ref/'inputs508/base'/program
    registry = ref/'program'
    # Both type builds use today's limited link driver. Only the directory
    # include changes. The prior build must reproduce the four archived files.
    recipes = out/'recipes'
    recipes.mkdir()
    for leaf in ('service-unwind251.sh','type-directory251.py','uno-link251.inc',
                 'inherited-names251.py','inherited-names251.inc','inherited-types251.list','registry-words251.py',
                 'desktop-objects251.py','readonly-frames251.ld'):
        shutil.copyfile(here/leaf,recipes/leaf)
    shutil.copyfile(ref/'type-directory251.inc',recipes/'type-directory251.inc')
    for key,media in [('prior',recipes), ('services',here)]:
        (out/key).mkdir()
        subprocess.run(['bash',media/'service-unwind251.sh','--types-only',runtime,stock],
                       cwd=out/key,check=True)
    subprocess.run(['bash',here/'registry-unwind251.sh',runtime,reader,manager,
                    out/'registry',commands,service,bases,registry],check=True)
    # A changed library alone cannot show that both the service catalog
    # and the type manager reached the link. Match all other units too.
    old = previous/'uno/objects-trial'
    new = out/'registry/objects-trial'
    units = {p.name for p in old.glob('*.o')}
    require(len(units)==26 and units=={p.name for p in new.glob('*.o')},
            'helper unit coverage')
    changed = {n for n in units if digest(old/n)!=digest(new/n)}
    require(changed=={'compbase.o','implbase_ex.o','typemanager.o','servicemanager.o'}, ('helper changes',changed))
    dest = out/'installed'
    for name in xml:
        (dest/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(registry/name,dest/name)
    shutil.copyfile(out/'registry/shared'/helper,dest/helper)
    subprocess.run(['bash',here/'check-service-xml251.sh',manager,registry,
                    previous/'uno/servicemanager.cxx',out/'registry/servicemanager.cxx',
                    out/'xml'],check=True)
    subprocess.run([sys.executable,'-IB',here/'check-query-bases251.py',
                    '/tmp/check/workdir/UnoApiHeadersTarget','/src/cppuhelper/source'],check=True)
    directory(registry,out/'directory')
    collect(ref,out,out/'overlay')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(required=True)
    for action in (select,validate,build,staged,directory):
        sub = subs.add_parser(action.__name__)
        sub.set_defaults(action=action)
        for key in signature(action).parameters:
            sub.add_argument(key,type=lambda p:Path(p).resolve())
    args=vars(parser.parse_args())
    args.pop('action')(**args)
