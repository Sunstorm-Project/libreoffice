# SPDX-License-Identifier: MPL-2.0
"""Package and replay the editor, native and startup batches as one build."""
import argparse
import os
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

media = Path(__file__).resolve().parent
control = '3a18629d60e8b36820f62a896539eed28528bb6e'
prefix = 'sunstorm/solaris/lo-replay'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def manifest(root):
    rows = []
    for file in sorted(root.rglob('*')):
        if file.is_symlink() or not (file.is_file() or file.is_dir()):
            raise ValueError(file)
        if file.is_file() and file != root/'SHA256SUMS':
            rows.append(f'{digest(file)}  {file.relative_to(root)}\n')
    return ''.join(rows)


def validate(root):
    if (root/'SHA256SUMS').read_text()!=manifest(root):
        raise ValueError('suite build kit has changed')
    here = root/'current/media251'
    batch = runpy.run_path(str(here/'startup-batch251.py'))
    batch['uno']['validate'](root/'uno508')
    batch['types']['validate'](root)
    batch['doc']['reference'](root/'docs508')
    desktop = runpy.run_path(str(here/'desktop-batch251.py'))
    if digest(root/'images_colibre.zip')!=desktop['archive_digest']:
        raise ValueError('wrong Colibre archive')
    panel = runpy.run_path(str(here/'panel-batch251.py'))
    if (digest(root/'icons/icons251.h')!=panel['icons'] or
            digest(root/'icons/toolbar251.hxx')!=digest(here/'toolbar251.hxx')):
        raise ValueError('toolbar asset mismatch')
    placement = root/'placement'
    expected = {'links.json','order.ld','order.ld.json'}
    if (placement/'pool.json').is_file():
        expected.add('pool.json')
    if placement.exists() and (not placement.is_dir() or
            {p.name for p in placement.iterdir()}!=expected):
        raise ValueError('incomplete desktop placement')
    return batch


def prepare(ref, target, *, placement=None, trace_services=False, sealed_types=False):
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=media.parent)
    revision = git('rev-parse','HEAD').decode().strip()
    git('diff','--exit-code',revision,'--','.')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        root = Path(tmp)/'bundle'
        root.mkdir()
        for tag, rev in [('current',revision),('prior',control)]:
            out = root/tag
            out.mkdir()
            subprocess.run(['tar','-xf','-','-C',out],check=True,
                           input=git('-C',str(media.parents[3]),'archive',rev+':'+prefix))
        if digest(root/'current/media251'/Path(__file__).name)!=digest(Path(__file__)):
            raise ValueError('commit the current recipe before preparing a build')
        # Customization uses the same sort menu as the Basic IDE. Only
        # the XML is required, with the revision fixed by this build kit.
        sortmenu=git('show',revision+':basctl/uiconfig/basicide/ui/sortmenu.ui')
        if sha256(sortmenu).hexdigest()!='51658079e71d08dc1e46891521017c7dc38f715c6bfdec0930b33a49c9a026d0':
            raise ValueError('review shared sort menu')
        (root/'sortmenu.ui').write_bytes(sortmenu)
        shutil.copyfile(ref/'images_colibre.zip',root/'images_colibre.zip')
        for name in ['uno508','docs508','icons']:
            shutil.copytree(ref/name,root/name,symlinks=True)
        types = runpy.run_path(str(root/'current/media251/type-consumers251.py'))
        if sealed_types:
            # The migrated archive retains the reviewed output of the 508
            # binary scan. Authenticate before copying or executing kit code.
            seal = '9b0b6af62eb3aa1c1c0c3111e0ad4f968138853939e65668d66404af5ef7e3d1'
            if digest(ref/'SHA256SUMS') != seal or manifest(ref) != (ref/'SHA256SUMS').read_text():
                raise ValueError('expected sealed kit138')
            shutil.copyfile(types['validate'](ref),root/'shared-types.list')
            types['validate'](root)
        else:
            types['prepare'](root,target.parent)
        if placement is not None:
            shutil.copytree(placement,root/'placement',symlinks=True)
        if trace_services:
            # This opt-in belongs to the sealed inputs of both helper links.
            (root/'trace-services251').write_text('diagnostic-only\n')
        (root/'REVISION').write_text(revision+'\n'+control+'\n')
        (root/'SHA256SUMS').write_text(manifest(root))
        validate(root)
        root.rename(target)
    print(revision,digest(target/'SHA256SUMS'),flush=True)


def commands(root,work,core,modules,details,live):
    here = root/'current/media251'
    base = Path('/tmp/shared508.VAK8Klc5')
    runtime = Path('/tmp/share198.03ipFELS/shared/libstdc++.so.6')
    active = Path('/tmp/calc492.lLpML0lj/altered/isolated-isolated')
    plan = {
        'startup':[here/'startup-batch251.py','build',root,work/'startup',base,
                   '/tmp/idl344.CeuMR1ci/build/trial','/tmp/forward362.EC0yrGC4/trial',
                   '/tmp/catalog413.TKgWsDC5/commands','/tmp/catalog310.sR20EE7q',
                   '/tmp/types320.LoahRBNO','/tmp/buff141.ihLCmDyN',
                   '/tmp/strings251.8QSSOG7c/control.so',core],
        'panel':[here/'panel-batch251.py','/tmp/routes502.U72diDOw/plugin/trial/linked/objects.list',
                 root/'icons',runtime,'/tmp/font197.Gdv6WLRU/shared',work/'panel'],
        'desktop':[here/'desktop-batch251.py','/src',root/'prior/media251',work/'desktop',
                   '--build','/tmp/check','/tmp/objects367.Ek26qYpA/release/desktop/commands',
                   base/'desktop/profile','--private','/tmp/heat415.vUD5QOyd/narrow/desktop',
                   '--jobs','2','--archive',root/'images_colibre.zip'],
        'calc':[here/'calc-batch251.py',modules,details,live,
                '/tmp/units434.6ohwoF7s/isolated-isolated',active,work/'calc'],
        'editors':[here/'editor-batch251.py',work,base,'/tmp/lo-sdk251/usr',
                   '/tmp/desktop365.GucA3AC8/services.rdb',active,'/tmp/tables303.Uc8NhziL',
                   '/tmp/calc315.Wpw03J9t/pre','/tmp/formatter251.4KOWMLb4/demand/hint.o',
                   runtime,'/tmp/streams438.Bahtn8zh/exact/engine-links',root/'uno508/inputs508.sha256']}

    if (root/'placement').is_dir():
        plan['editors'].extend(['--placement',root/'placement'])
    return plan


def build(work,core,modules,details,live):
    root = media.parent.parent
    batch = validate(root)
    if work.exists() or work.is_symlink() or work.is_relative_to(root):
        raise ValueError('use fresh output outside the build kit')
    plan = commands(root,work,core,modules,details,live)
    inputs = {Path(arg) for args in plan.values() for arg in args if Path(arg).is_absolute()
              and not Path(arg).is_relative_to(work)}
    inputs.update([modules/'commands',modules/'split/sc/source/core/tool/addincol.o',
                   modules/'split/sd/source/core/drawdoc4.o',
                   live/'formula-demand251.hxx',live/'compile.sh',live/'input.o',
                   *[details/(stem+ext) for stem in ('cellsh1','funcdesc') for ext in ('.o','.cxx')]])
    missing = sorted(str(f) for f in inputs if not f.exists())
    if missing:
        raise ValueError(('missing archived inputs',missing))
    if not core.is_file() or any(c.isspace() for p in [*inputs,work] for c in str(p)):
        raise ValueError('check the interaction core and cross-build paths')
    work.mkdir()
    shutil.copyfile(root/'REVISION',work/'REVISION')
    with (work/'inputs.tsv').open('x') as log:
        print(digest(root/'SHA256SUMS'),root,sep='\t',file=log)
        for f in sorted(inputs):
            if f.is_file():
                print(digest(f),f,sep='\t',file=log)
    # The native and Weld compilations consume only sealed inputs. Collect
    # both sets of diagnostics before starting the dependent suite links.
    independent = ('panel','desktop')
    failures = []
    for name in (*independent,*(key for key in plan if key not in independent)):
        if failures and name not in independent:
            raise RuntimeError(('failed UI builds', failures))
        args = plan[name]
        print('building',name,flush=True)
        log = work/(name+'.log')
        with log.open('xb') as output:
            result = subprocess.run([sys.executable,'-IB',*args],cwd=work,stdout=output,
                           # Nested shell recipes import helpers from the sealed kit.
                           env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1'},
                           stderr=subprocess.STDOUT,check=False)
            if result.returncode:
                if name not in independent:
                    result.check_returncode()
                failures.append((name,result.returncode))
    # Export only reviewed paths. The Mac independently verifies each
    # receipt and the archived controls before publishing the new inputs.
    desktop = work/'ordered' if (root/'placement').is_dir() else work
    links = desktop/('pooled' if (root/'placement/pool.json').is_file() else 'linked')
    runpy.run_path(str(media/'constant-owners251.py'))['export'](links/'trial',work/'owners')
    files = ['owners','REVISION','inputs.tsv','desktop/objects.tsv','calc/objects.tsv','odf/objects.tsv',
             'panel/SHA256SUMS','panel/trial/libvclplug_genlo.so','editors']
    files.extend(name+'.log' for name in plan)
    files.extend('startup/'+name for name in batch['coverage']())
    if validate(root)['coverage']()!=batch['coverage']():
        raise ValueError('changed build kit')
    archive = work/'transfer.tar.partial'
    subprocess.run(['tar','-cf',archive,*files],cwd=work,check=True)
    archive.rename(work/'transfer.tar')


if __name__=='__main__':
    import inspect
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(required=True)
    for fn in (prepare,validate,build):
        sub = actions.add_parser(fn.__name__)
        sub.set_defaults(fn=fn)
        for key in inspect.signature(fn).parameters:
            if key in ('trace_services','sealed_types'):
                sub.add_argument('--'+key.replace('_','-'),action='store_true')
                continue
            sub.add_argument('--placement' if key=='placement' else key,type=lambda s:Path(s).absolute())
    options = vars(parser.parse_args())
    options.pop('fn')(**options)
