# SPDX-License-Identifier: MPL-2.0
"""Build the optional UNO providers against one sealed, pooled desktop."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys


def build(kit, work, dest):
    media = kit/'current/media251'
    def recipe(name):
        return runpy.run_path(str(media/(name+'251.py')))
    suite = recipe('suite-batch')
    batch = suite['validate'](kit)
    uno = batch['uno']
    require,digest,helper = (uno[k] for k in ('require','digest','helper'))
    require(not dest.exists() and not dest.is_symlink() and
            not any(dest.is_relative_to(p) for p in (kit,work)), 'use a fresh provider directory')
    require((work/'REVISION').read_bytes()==(kit/'REVISION').read_bytes() and
            (work/'inputs.tsv').read_text().splitlines()[0].split('\t') ==
            [digest(kit/'SHA256SUMS'),str(kit)], 'different suite build')
    recipe('desktop-batch')['verify_receipt'](work/'desktop/objects.tsv')
    ordered = work/'ordered'
    pool = json.loads((kit/'placement/pool.json').read_text())
    require(pool['before']==recipe('desktop-runs')['link_hashes'](ordered),
            'wrong ordered desktop')
    for mode in ('control','trial'):
        expected = pool['after'][mode]
        require(digest(ordered/'pooled'/mode/'soffice.bin')==expected==
                digest(work/'editors/desktop'/mode/'soffice.bin'), 'wrong pooled desktop')
    # Use the same userland SDK, runtime and URE sources as the suite.
    # None of the Calc-only paths is consumed by these two commands.
    plan = suite['commands'](kit,work,None,None,None,None)
    _,action,root,startup,_,reader,manager,commands,service,bases,*_ = plan['startup']
    _,source,_,sdk,_,_,_,_,_,runtime,*_ = plan['editors']
    require((action,root,source,startup)==('build',kit,work,work/'startup') and
            Path(runtime).name=='libstdc++.so.6', 'unexpected build commands')
    dest.mkdir()
    link = dest/'link'
    registry = dest/'registry'
    program = kit/'uno508/program'
    subprocess.run(['bash',media/'provider-split251.sh',ordered,program,sdk,
                    Path(runtime).parent,link],check=True)
    shutil.copyfile(program/'services.rdb',link/'services.rdb')
    subprocess.run(['bash',media/'registry-unwind251.sh',
                    kit/'uno508/inputs508/runtime/standard/shared',reader,manager,
                    registry,commands,service,bases,link],check=True)

    # Splitting changes registration, not any of the other 25 URE units.
    original = startup/'uno/registry'
    def objects(root):
        return {p.name:digest(p) for p in (root/'objects-trial').glob('*.o')}
    a,b = map(objects,(original,registry))
    require(len(a)==26 and a.keys()==b.keys() and
            {name for name in a if a[name]!=b[name]}=={'servicemanager.o'},
            'unexpected provider helper inputs')
    for mode in ('baseline',*uno['modes']):
        uno['compare'](original/mode/helper,registry/mode/helper,mode!='baseline')
    uno['shared']['verify_services'](registry,uno['Image'],require,[helper])
    shutil.copyfile(registry/'shared'/helper,link/helper)
    recipe('service-bank')['verify'](link,check_peers=True)
    require((b'uno251 end %u' in (link/helper).read_bytes()) ==
            (kit/'trace-services251').is_file(), 'provider trace build mismatch')
    suite['validate'](kit)
    recipe('provider-stage')['collect'](link,registry,dest/'bundle')


if __name__=='__main__':
    build(*(Path(name).absolute() for name in sys.argv[1:]))
