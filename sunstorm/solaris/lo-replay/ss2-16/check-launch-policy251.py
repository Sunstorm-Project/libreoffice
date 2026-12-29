# SPDX-License-Identifier: MPL-2.0
"""Exercise policy checks with private copies of six pre-policy SS2 logs."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

suite=runpy.run_path(str(Path(__file__).with_name('compare-suite251.py')))
apps,policy=suite['apps'],suite['policy']
vm,package=map(Path,sys.argv[1:])
assert policy['batch'](vm,apps)==('unrecorded','unrecorded')


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('accepted invalid policy')


with TemporaryDirectory() as directory:
    root=Path(directory)
    for mode,flag in [('normal','--nologo'),('norestore','--norestore')]:
        dest=root/mode
        for app,(folder,ext,_) in apps.items():
            (dest/folder).mkdir(parents=True)
            for phase in ('open','reopen'):
                rel=Path(folder)/(app+'-'+phase+'.log')
                before=(vm/rel).read_bytes()
                mark=f'launch251 {flag} fresh {ext[1:]} 372\r\n'.encode()
                (dest/rel).write_bytes(before.replace(b'begin ',mark+b'begin ',1))
        assert policy['batch'](dest,apps)==(mode,'fresh')
    reject(policy['compare'],[root/'normal',root/'norestore'],apps)
    reject(policy['compare'],[root/'normal',vm],apps)
    assert policy['compare']([vm,dest],apps,package)==('norestore','fresh')
    reject(policy['compare'],[vm,root/'normal'],apps,package)
    historical=root/'historical'
    (historical/'tree').mkdir(parents=True)
    (historical/'SHA256SUMS').write_bytes((package/'SHA256SUMS').read_bytes())
    (historical/'tree/office-run.sh').write_bytes(b'changed')
    reject(policy['compare'],[vm,dest],apps,historical)
    log=dest/rel
    valid=log.read_bytes()
    for bad in (before, valid+mark, mark+before, before+mark, valid.replace(b'--norestore',b'--bad'),
                valid.replace(b'--norestore',b'--nologo'),valid.replace(b'fresh',b'reuse'),
                valid.replace(b'odg 372',b'ods 372'),valid.replace(b'372\r\n',b'0\r\n')):
        log.write_bytes(bad)
        reject(policy['batch'],dest,apps)
    log.write_bytes(valid)
    assert policy['records'](dest,apps)[1]=='unrecorded'
    for service in (b'private',b'system'):
        for path in dest.glob('*/*-*.log'):
            raw=path.read_bytes()
            line,=[line for line in raw.splitlines() if line.startswith(b'launch251 ')]
            path.write_bytes(raw.replace(line,line.split(b' 372')[0]+b' 372 '+service))
        assert policy['records'](dest,apps)[1]==service.decode('ascii')
        log.write_bytes(valid)
        reject(policy['batch'],dest,apps)
        log.write_bytes(valid.replace(b' 372',b' 372 invalid'))
        reject(policy['batch'],dest,apps)
        log.write_bytes(valid.replace(b' 372',b' 372 '+service))
    for i,path in enumerate(sorted(dest.glob('*/*-*.log'))):
        path.write_bytes(path.read_bytes().replace(b' fresh ', b' reuse ' if i else b' initialize '))
    assert policy['batch'](dest,apps)==('norestore','shared')
print('Six historical logs and synthetic policy records, order, flags, extensions and profile checks passed')
