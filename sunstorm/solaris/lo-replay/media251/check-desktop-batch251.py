# SPDX-License-Identifier: MPL-2.0
"""Check the batch routing against the 508 source, without a cross compiler."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'desktop-batch251.py'))
src = Path(sys.argv[1]).resolve()
archive = Path(sys.argv[2]).resolve()
base = '3a18629d60e8b36820f62a896539eed28528bb6e'
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for recipe in ('font-demand.py','cache-budget.py','media251/indexed-icons251.inc',*('media251/'+f+'251.py' for f in
                   ['icon-index','script-runs','layout-storage','input-demand','autocorrect','path-storage'])):
        target = root/'original'/recipe
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(subprocess.check_output(
            ['git','show',base+':sunstorm/solaris/lo-replay/'+recipe],cwd=here))
    invalid = root/'other.zip'
    invalid.write_bytes(b'wrong archive')
    try:
        ops['sources'](src,root/'original/media251',root/'invalid',invalid)
    except ValueError as exc:
        assert 'Colibre input mismatch' in str(exc)
    else:
        raise AssertionError('accepted wrong Colibre ZIP')
    out = root/'batch'
    units = ops['sources'](src,root/'original/media251',out,archive)
    # Captured gbuild recipes use the builder's mount points.
    build_src = Path('/src')
    build_dir = Path('/tmp/check')
    profile = root/'reference'
    profile.mkdir()
    names = [line.split()[0] for line in (here/'desktop-overlay251.list').read_text().splitlines()]
    names.extend('objects/'+unit+'.o' for unit in (here/'desktop-o2251.list').read_text().splitlines())
    names.append('objects/framework/source/services/pathsettings.o')
    (profile/'body').write_text('\n'.join(names)+'\n')
    commands = root/'commands'
    selected = {}
    with commands.open('w') as log:
        for name,(stem,_,_) in ops['desktop']['inventory'](profile)[1].items():
            key=Path(stem).name
            if key not in ops['changed']:
                continue
            selected[name] = key
            (profile/name).parent.mkdir(exist_ok=True,parents=True)
            unit = Path('sources/icon-index251.hxx') if key==ops['icon_unit'] else units[key]
            (profile/name).write_bytes((out/'control'/unit).read_bytes())
            print(f'sparc-sun-solaris2.7-g++ -mcpu=v7 -fPIC -O2 -c $S/{stem}.cxx -o $W/CxxObject/{stem}.o',file=log)

    seen = set()
    run = subprocess.run
    def route(args, **kwargs):
        if args[0]=='bash':
            return run(args,**kwargs)
        target = Path(args[args.index('-o')+1])
        source = Path(args[args.index('-c')+1])
        mode = target.relative_to(out).parts[0]
        name = str(target.relative_to(out/mode))
        key = selected[name]
        if key==ops['icon_unit']:
            assert kwargs['cwd']==out/mode/'sources' and source.name=='ImplImageTree251.cxx'
            assert '-I/src/vcl/source/image' in args
            source = kwargs['cwd']/'icon-index251.hxx'
        else:
            assert source==out/mode/units[key] and kwargs['cwd']==build_src
        assert ('-Os' in args)==(key!='fontconfig') and '-ffunction-sections' in args
        if key in ('TextLayoutCache','impglyphitem'):
            assert '-I'+str(out/mode/'sources/include') in args
        seen.add((mode,key))
        target.write_bytes(source.read_bytes())

    # A stale control must fail before any profile is emitted.
    stale = profile/next(iter(selected))
    prior = stale.read_bytes()
    stale.write_bytes(b'stale')
    fresh = root/'fresh'
    ops['sources'](src,root/'original/media251',fresh,archive)
    with patch('subprocess.run',route):
        try:
            ops['rebuild'](build_src,build_dir,commands,profile,out,units,2)
        except ValueError as exc:
            assert 'unexpected object identity' in str(exc)
        else:
            raise AssertionError('accepted stale profile')
        assert not (out/'profile').exists() and not (out/'objects.tsv').exists()
        stale.write_bytes(prior)
        out = fresh
        seen.clear()
        ops['rebuild'](build_src,build_dir,commands,profile,out,units,2)
    assert len(seen)==14 and len((out/'objects.tsv').read_text().splitlines())==7
    for name,key in selected.items():
        if key==ops['icon_unit']:
            units[key]=Path('sources/icon-index251.hxx')
        assert (profile/name).read_bytes()==(out/'control'/units[key]).read_bytes()
        assert (out/'profile'/name).read_bytes()==(out/'trial'/units[key]).read_bytes()
    assert not (profile/'body').samefile(out/'profile/body')
    print('Seven paired routes, stale control rejection and private profile copy passed')
