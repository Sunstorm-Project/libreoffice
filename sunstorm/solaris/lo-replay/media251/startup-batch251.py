# SPDX-License-Identifier: MPL-2.0
"""Build the common startup libraries together and check the integrated tree."""
from pathlib import Path
import argparse
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
uno = runpy.run_path(str(here/'uno-batch251.py'))
types = runpy.run_path(str(here/'type-consumers251.py'))
doc = runpy.run_path(str(here/'document-batch251.py'))
private = runpy.run_path(str(here/'private-unwind251.py'))
bib = runpy.run_path(str(here/'bibliography251.py'))
clients = {Path('runtime/private')/mode/rel.name
           for mode in ('control','unwind','shared') for rel in private['targets']}
database = Path('runtime/bibliography/shared')/bib['name']
additions = clients | {database} | set(doc['locale_paths'])
require, digest = uno['require'], uno['digest']


def coverage():
    reader = uno['idl']
    registry = {Path('runtime')/group/mode/name
                for group,name in uno['groups'].items() for mode in uno['modes']}
    registry.update(Path('runtime/registry')/mode/reader for mode in uno['modes'])
    registry.add(Path('libraries')/reader)
    documents = {doc['documents']/'ordered'/name for name in doc['active']}
    documents.update(doc['locale_paths'])
    for name in doc['relinked']:
        documents.update(doc['documents']/mode/name for mode in doc['modes'])
        documents.add(Path('libraries')/name)
    require(len(registry)==10 and len(documents)==28 and registry.isdisjoint(documents),
            'startup coverage changed')
    require(len(clients)==9 and len(additions)==18,'provider coverage changed')
    return {'types':types['outputs'],'uno/overlay':registry,'documents/changes':documents,
            'providers':clients | {database}, 'sampler':{Path('native/watch251')}}


def verify(out, inputs, *, installed, hashes=None):
    # Always enumerate expected paths independently of the exported manifests.
    # Check the original copy before staging and the installed copies afterwards.
    from hashlib import sha256
    hashes = hashes or inputs.parent/'inputs508.sha256'
    stock = uno['package_inputs'](hashes)
    if not installed:
        found = set()
        for path in inputs.rglob('*'):
            key = path.relative_to(inputs)
            require(not path.is_symlink(),('unexpected archive link',key))
            if path.is_file():
                h = sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda:stream.read(1024*1024),b''):
                        h.update(chunk)
                require(h.hexdigest()==stock.get(key),('archive changed',key))
                found.add(key)
        require(found==set(stock),'incomplete archive')
    changes = {}
    for folder,keys in coverage().items():
        root = out/folder
        lines = []
        for key in sorted(keys):
            src = root/key
            dst = inputs/key
            added = key in additions
            require((key not in stock)==added and src.is_file() and not src.is_symlink()
                    and src.resolve()==src and dst.resolve()==dst and not dst.is_symlink(),key)
            value = digest(src)
            if added and not installed:
                require(not dst.exists(),key)
            else:
                require(dst.is_file() and value!=stock.get(key)
                        and digest(dst)==(value if installed else stock[key]),
                        ('unexpected startup link',key))
            lines.append(f'{value}  {key}')
            changes[key] = src
        require((root/'SHA256SUMS').read_text().splitlines()==lines,folder)
    for rel in private['targets']:
        key = Path('libraries' if rel.name=='libsstcalendar.so' else 'native')/rel.name
        control = changes[Path('runtime/private/control')/rel.name]
        require(digest(control)==stock[key]==digest(inputs/key),('private baseline changed',key))
    for name in (uno['idl'],*doc['relinked']):
        group = 'registry' if name==uno['idl'] else 'documents'
        require(digest(changes[Path('libraries')/name])==
                digest(changes[Path('runtime')/group/'control'/name]),name)
    pairs = [(Path('runtime/registry'),uno['helper'],('baseline',*uno['modes']))]
    for name in doc['active']:
        first = 'services/shared' if name==doc['files'] else 'documents/shared'
        pairs.append((Path('runtime'),name,(first,'documents/ordered')))
    for folder,name,modes in pairs:
        h = sha256()
        for mode in modes:
            key = folder/mode/name
            if key not in changes:
                require(digest(inputs/key)==stock[key],('wrong pair baseline',key))
            h.update(changes.get(key,inputs/key).read_bytes())
        if installed:
            print('review',name,h.hexdigest())
    return changes


def build(ref, out, previous, reader, manager, commands, service, bases, package, sal, core):
    out.mkdir()
    def run(script,*args):
        subprocess.run([sys.executable,'-IB',here/script,'build',*args],check=True)
    # The control must reproduce the installed sampler, including its
    # Solaris ABI, before exporting the opt-in process counter variant.
    import shutil
    watch = Path('native/watch251')
    stock = uno['package_inputs'](ref/'uno508/inputs508.sha256')[watch]
    for mode in ('prior','current'):
        folder = out/('watch-control' if mode=='prior' else 'sampler')
        target = folder/watch
        target.parent.mkdir(parents=True)
        media = ref/mode/'media251'
        shutil.copyfile(media/'watch251.c',target.with_suffix('.c'))
        subprocess.run(['bash',media/'watch251.sh',target.parent],check=True)
        require((digest(target)==stock)==(mode=='prior'),('unexpected phase watcher',mode))
        target.with_suffix('.c').unlink()
    (out/'sampler/SHA256SUMS').write_text(f'{digest(target)}  {watch}\n')
    providers = out/'providers'
    runtime = providers/'runtime'
    runtime.mkdir(parents=True)
    standard = ref/'uno508/inputs508/runtime/standard/shared'
    subprocess.run(['bash',here/'private-batch251.sh',out/'private-work',runtime/'private',
                    standard/private['runtime'],sal,core],check=True)
    locale = out/'private-work/services'
    subprocess.run([sys.executable,'-IB',here/'bibliography251.py',
                    standard,out/'bibliography'],check=True)
    types['build'](ref,out)
    run('uno-batch251.py',ref/'uno508',out/'uno',reader,manager,commands,service,bases,previous)
    run('document-batch251.py',ref/'docs508',out/'documents',previous/'config',package,locale)
    (providers/database).parent.mkdir(parents=True)
    (out/'bibliography/shared'/bib['name']).rename(providers/database)
    (providers/'SHA256SUMS').write_text(''.join(
        f'{digest(providers/key)}  {key}\n' for key in sorted(coverage()['providers'])))


def stage(out, inputs, target):
    transfer(out,inputs,target,None,None)


def combined(out, inputs, target, editors, panel):
    transfer(out,inputs,target,editors,panel)


def transfer(out, inputs, target, editors, panel):
    import shutil
    import tempfile
    require(inputs.name=='inputs508' and not target.exists() and not target.is_symlink()
            and inputs.parent==target.parent,'use a fresh input directory')
    changes = verify(out,inputs,installed=False)
    # Keep the archive immutable. Clone the input tree on the Mac only once,
    # then install all changes before making the new tree visible.
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        copy = Path(scratch)/'inputs'
        subprocess.run(['cp','-cR',inputs,copy],check=True)
        for key,src in changes.items():
            (copy/key).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,copy/key)
        verify(out,copy,installed=True,hashes=inputs.parent/'inputs508.sha256')
        if editors is not None:
            native = runpy.run_path(str(here/'panel-batch251.py'))
            native['install'](panel,copy,inputs.parent/'toolchain/openwin/lib')
            op = runpy.run_path(str(here/'editor-batch251.py'))
            op['install'](editors,copy,inputs.parent/'build508/tree'/uno['program'])
        copy.rename(target)


def staged(ref,out,inputs,tree,*,providers=None):
    verify(out,inputs,installed=True)
    uno['staged'](ref/'uno508',out/'uno/overlay',tree,providers=providers)
    program = tree/uno['program']
    require(digest(program/types['registry'])==types['result_hash']
            and digest(program/'types.rdb')==digest(ref/'uno508/program/types.rdb')
            and digest(program/'types/oovbaapi.rdb')==digest(inputs/'base'/uno['program']/'types/oovbaapi.rdb'),
            'wrong staged type providers')
    doc['reference'](ref/'docs508')
    doc['recipe']['verify'](inputs/doc['documents'],tree/uno['program'])
    runpy.run_path(str(here/'filter-fields251.py'))['verify_packed'](
        tree/'libreoffice/share/registry')
    runpy.run_path(str(here/'controller-records251.py'))['verify_packed'](
        tree/'libreoffice/share/registry')
    demand = doc['demand']
    original = inputs/'base'/uno['program']
    reference = demand['expected']({k:doc['Image'](original/k) for k in demand['stock']})
    demand['verify'](tree/uno['program'],reference)
    for key in doc['locale_paths']:
        uno['check_text'](inputs/key,tree/uno['program']/key.name)
    uno['check_text'](inputs/database,tree/uno['program']/bib['name'])
    for rel in private['targets']:
        uno['check_text'](inputs/'runtime/private/shared'/rel.name,tree/rel)
    for leaf,h in bib['presets'].items():
        require(digest(tree/'libreoffice/share/bibliography251'/leaf)==h and
                not (tree/'libreoffice/presets/database'/leaf).exists(),leaf)
    require(digest(tree/'libreoffice/presets/database'/bib['marker'])==digest(here/bib['marker']),
            'missing bibliography marker')


if __name__=='__main__':
    from inspect import signature
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(required=True)
    for action in (build,stage,combined,staged):
        sub = subs.add_parser(action.__name__)
        sub.set_defaults(action=action)
        for key in signature(action).parameters:
            sub.add_argument(key,type=lambda p:Path(p).resolve())
    args = vars(parser.parse_args())
    args.pop('action')(**args)
