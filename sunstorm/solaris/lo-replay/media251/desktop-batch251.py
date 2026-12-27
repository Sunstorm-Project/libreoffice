# SPDX-License-Identifier: MPL-2.0
"""Replay the desktop text and path changes against a verified prior profile."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
desktop = runpy.run_path(str(here/'desktop-objects251.py'))
digest = desktop['digest']
# These are the complete outputs of refresh_text and path-storage.
changed = {'impglyphitem', 'CommonSalLayout', 'TextLayoutCache', 'fontconfig', 'svxacorr', 'pathsettings'}
unchanged = {'fontcache', 'loadenv', 'pathoptions'}


def sources(src, prior, out):
    out.mkdir()
    for mode, recipes in [('control',prior), ('trial',here)]:
        root = out/mode
        generated = root/'sources'
        budget = runpy.run_path(str(recipes.parent/'cache-budget.py'))
        header = generated/budget['lru']
        header.parent.mkdir(parents=True)
        header.write_text(budget['charge_keys']((src/budget['lru']).read_text()))
        desktop['refresh_text'](src,generated,recipes,trial=mode=='trial')
        subprocess.run([sys.executable,'-IB',recipes/'path-storage251.py',src,root/'changed'],
                       check=True)
    left, right = out/'control', out/'trial'
    files = set(desktop['files'](left))
    if files != set(desktop['files'](right)):
        raise ValueError('different source inventories')
    units = {f.stem:f for f in files if f.suffix=='.cxx'}
    if units.keys()!=changed|unchanged or len(files)!=len(units)+2:
        raise ValueError(('unexpected desktop sources',files))
    delta = {f for f in files if digest(left/f)!=digest(right/f)}
    if delta!={units[k] for k in changed}|{Path('sources')/budget['lru']}:
        raise ValueError(('review generated desktop changes',delta))
    print('changed sources',*sorted(delta),flush=True)
    return units


def rebuild(src, build, commands, profile, out, units, jobs):
    # Reject links before making a copy rather than following an external
    # target while populating the next profile.
    for _ in desktop['files'](profile):
        pass
    _, inventory = desktop['inventory'](profile)
    selected = {}
    for name, unit in inventory.items():
        stem, file, options = unit
        key = Path(stem).name
        if key not in changed:
            continue
        source = Path('sources')/file if file else Path('changed')/(stem+'.cxx')
        if source != units[key] or key in selected or not options.endswith('+split'):
            raise ValueError(('ambiguous profile input',name,source))
        selected[key] = name
    if selected.keys()!=changed:
        raise ValueError(('missing desktop objects',changed-selected.keys()))
    names = sorted(selected.values())
    table = desktop['commands'](commands,{inventory[n][0] for n in names},src,build)

    def compile_pair(name):
        for mode in ('control','trial'):
            root = out/mode
            obj = root/name
            obj.parent.mkdir(parents=True,exist_ok=True)
            args = desktop['gbuild_unit'](table,src,root/'sources',root/'changed',
                                         inventory[name],obj)
            args.append('-ffunction-sections')
            with obj.with_suffix('.log').open('xb') as log:
                subprocess.run(args,cwd=src,stdout=log,stderr=subprocess.STDOUT,check=True)
            if (digest(obj)==digest(profile/name)) != (mode=='control'):
                raise ValueError(('unexpected object identity',mode,name))

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(compile_pair,names))
    # Build the private profile in one copy pass. No hard links back to
    # the baseline, which must remain usable for independent verification.
    old = {name:digest(profile/name) for name in names}
    if any(old[n]!=digest(out/'control'/n) for n in names):
        raise ValueError('profile changed during compilation')
    def install(source,dest):
        name = str(Path(source).relative_to(profile))
        if name in old:
            return shutil.copyfile(out/'trial'/name,dest)
        return shutil.copy2(source,dest)
    target = out/'profile'
    shutil.copytree(profile,target,copy_function=install,symlinks=True)
    with (out/'objects.tsv').open('x') as receipt:
        for name in names:
            new = digest(target/name)
            if new!=digest(out/'trial'/name) or old[name]!=digest(profile/name):
                raise ValueError(('incorrect replacement',name))
            print(old[name],new,name,sep='\t',file=receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('src','prior_media','out'):
        parser.add_argument(arg,type=lambda s: Path(s).resolve())
    parser.add_argument('--build',nargs=3,type=lambda s: Path(s).resolve(),
                        metavar=('BUILD','COMMANDS','PROFILE'))
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    if args.build and args.out.is_relative_to(args.build[2]):
        parser.error('output must be outside the prior profile')
    units=sources(args.src,args.prior_media,args.out)
    if args.build:
        rebuild(args.src,*args.build,args.out,units,args.jobs)
