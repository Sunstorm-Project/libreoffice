#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Offline suite replay, incremental plugin build and SS2 suite runner for the 771 baseline."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import time

here = Path(__file__).resolve().parent
media = here.parent/'media251'
ss2 = here.parent/'ss2-16'
root = Path.home()/'development/sunstorm'
runs = root/'work/lo-runs'
cache = runs/'local251'
kit = root/'work/lo-assembly/kit166'
archive = runs/'motif771/work/transfer.tar'
plugin = 'libvclplug_genlo.so'
revision = '82b281b92a27fb5e3ff57e467653cd2a6ed8532c'
original = '3c73a207522bf1fa49628e25b19ff847f1d88e5c16f3ea8f5b35ad131b2b9d96'
kit_hash = 'd1218c6874089f2ddacae226328f3b238084e99f66b9349722a197a86d286606'
transfer_hash = '203da6fc716a8dd4023f41fe655a06e782a0f8845f0fc35cd7f21cffeeae7783'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def check(path, expected):
    if path.is_symlink() or digest(path) != expected:
        raise ValueError(f'changed input: {path}')


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def inputs(trace_clip=False):
    check(kit/'SHA256SUMS', kit_hash)
    check(archive, transfer_hash)
    runpy.run_path(str(media/'suite-batch251.py'))['validate'](kit)
    # A sealed core must never mask changes outside this overlay.
    names = subprocess.check_output(['git','diff','--name-only','--no-relative','-z', revision], cwd=here.parent).decode()
    changed = {}
    for name in filter(None, names.split('\0')):
        if name in ('sunstorm/solaris/README.md','sunstorm/solaris/TESTING.md'):
            continue
        if not name.startswith('sunstorm/solaris/lo-replay/'):
            raise ValueError(f'full suite build required for {name}')
        name = name.removeprefix('sunstorm/solaris/lo-replay/')
        p = here.parent/name
        if name.startswith(('local251/', 'ss2-16/')) or name in (
                'media251/provider-stage251.py','media251/check-suite-stage251.py',
                'media251/check-native-paint251.py',
                'media251/check-icon-upload251.py','media251/check-panel-events251.py','media251/check-form251.py','media251/check-canvas-capture251.py',
                'replay.sh','replay-source.sha256'):
            continue
        if not (p.parent == media and p.is_file() and not p.is_symlink() and
                p.name in ('native-panel.c','native-panel.cxx','icon-pixmap251.h',
                           'toolbar-choice251.inc','native-menu251.inc','native-scroll251.inc',
                           'native-strip251.inc',
                           'native-warning251.inc','native-cde-icon251.inc',
                           'native-row-art251.inc','native-button-icon251.inc',
                           'native-widgetops251.inc','native-celledit251.inc',
                           'native-canvas251.inc','native-form251.inc','native-window251.inc') and
                (kit/'current'/name).is_file()):
            raise ValueError(f'full suite build required for {name}')
        changed[name] = digest(p)
    files = [media/'provider-stage251.py',media/'check-suite-stage251.py',
             media/'check-icon-upload251.py',media/'check-native-paint251.py',
             media/'check-panel-events251.py',media/'check-form251.py',media/'check-canvas-capture251.py', *[here/n for n in
             ('run.py','worker.sh','worker-id.py','worker-paths.py','build.sh','compiler.py','stage.sh','full.sh','replay-core.sh','members','core.py')]]
    key = dict(kit=kit_hash, transfer=transfer_hash, overlay=changed,
               tools={p.name:digest(p) for p in files})
    if trace_clip:
        key['clip_probe']=digest(here/'clip-probe.cxx')
    return key


def inventory(pkg):
    return runpy.run_path(str(ss2/'package-ufs251.py'))['inventory'](pkg)


def executable_files(files):
    return sorted(name for name, (_, _, executable) in files.items() if executable)


def panel_build(tmp, key):
    received = tmp/'received'
    received.mkdir()
    run('tar','xf',archive,'-C',received)
    if not key['overlay'] and 'clip_probe' not in key:
        # The sealed transfer already contains the audited plugin. Only
        # rebuild it when there are actual native source changes.
        return received/'panel'
    # Use only sealed inputs and the explicitly recorded working-tree changes.
    source = tmp/'source'
    shutil.copytree(kit/'current/media251',source/'media251')
    for name, value in key['overlay'].items():
        shutil.copyfile(here.parent/name,source/name)
        check(source/name,value)
    if 'clip_probe' in key:
        shutil.copyfile(here/'clip-probe.cxx',source/'clip-probe.cxx')
        check(source/'clip-probe.cxx',key['clip_probe'])
    with (tmp/'request.tar').open('wb') as stream, tarfile.open(fileobj=stream,mode='w') as tf:
        for p in (source, kit/'icons', here/'compiler.py'):
            tf.add(p, arcname=p.name)
    with (tmp/'request.tar').open('rb') as src, (tmp/'panel.tar').open('wb') as dst:
        run('bash',here/'worker.sh',stdin=src,stdout=dst)
    panel = received/'panel'
    with tarfile.open(tmp/'panel.tar') as tf:
        expected = {'panel/SHA256SUMS', 'panel/trial/'+plugin}
        for item in tf:
            if not item.isfile() or item.name not in expected:
                raise ValueError(item.name)
            expected.remove(item.name)
            (received/item.name).write_bytes(tf.extractfile(item).read())
        if expected:
            raise ValueError(expected)
    return panel


def build(tmp, key, full=False):
    bundle = runs/'motif771/providers/bundle'
    if full:
        if key['overlay']:
            raise ValueError('seal edited native sources in a new kit before a full replay')
        core = runpy.run_path(str(here/'core.py'))
        core['cross'](kit,kit_hash,tmp)
        bundle = core['compare'](tmp,archive,kit_hash)
        panel = tmp/'received/panel'
    else:
        panel = panel_build(tmp,key)
    modified = bool(key['overlay']) or 'clip_probe' in key
    if modified and digest(panel/'trial'/plugin) == original:
        raise ValueError('overlay produced no change to the native plugin')
    if not modified:
        check(panel/'trial'/plugin,original)
    print('staging',digest(panel/'trial'/plugin),flush=True)
    with (cache/'stage.log').open('w') as log:
        run('bash',here/'stage.sh',root,tmp,bundle,kit,stdout=log,stderr=subprocess.STDOUT)
    if inputs('clip_probe' in key) != key:
        raise ValueError('inputs changed during build')
    new = tmp/'suite/final'
    receipt = dict(inputs=key, manifest=digest(new/'SHA256SUMS'),
                   executables=executable_files(inventory(new)), plugin=digest(panel/'trial'/plugin))
    (tmp/'receipt').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    target = cache/'package'
    if target.exists():
        target.rename(tmp/'old')
    try:
        new.rename(target)
        (tmp/'receipt').replace(cache/'receipt.json')
    except BaseException:
        if target.exists():
            target.rename(new)
        if (tmp/'old').exists():
            (tmp/'old').rename(target)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['verify','build','full','media','test'])
    parser.add_argument('--rebuild',action='store_true',help='rerun linking and all package gates')
    parser.add_argument('--trace-clip',action='store_true',help='private Writer caret diagnostic build')
    args = parser.parse_args()
    if args.trace_clip and args.mode not in ('build','test'):
        parser.error('--trace-clip requires build or test')
    os.umask(0o077)
    if args.mode == 'verify':
        run('bash',here/'worker.sh','verify')
        return
    cache.mkdir(exist_ok=True)
    if cache.resolve() != cache or here != root/'work/lo-solaris-dev/sunstorm/solaris/lo-replay/local251':
        raise ValueError('use the local Sunstorm worktree')
    with (cache/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        start = time.monotonic()
        key = inputs(args.trace_clip)
        stamp = cache/'receipt.json'
        old = json.loads(stamp.read_text()) if stamp.exists() else {}
        if args.mode == 'full' or args.rebuild or key != old.get('inputs'):
            reserve = 24 if args.mode == 'full' else 8
            if shutil.disk_usage(cache).free < reserve*1024**3:
                raise OSError(f'less than {reserve} GiB free')
            with tempfile.TemporaryDirectory(dir=cache,prefix='assembly-') as scratch:
                build(Path(scratch),key,args.mode == 'full')
        else:
            print('reuse audited package')
        pkg = cache/'package'
        receipt = json.loads(stamp.read_text())
        check(pkg/'SHA256SUMS',receipt['manifest'])
        files = inventory(pkg)
        if receipt['executables'] != executable_files(files):
            raise ValueError('package execute permissions changed')
        print(len(files),'files verified in',round(time.monotonic()-start,2),'seconds',pkg,flush=True)
        if args.mode in ('media','test'):
            run('bash',here/'test.sh',root,cache,args.mode,
                env=dict(os.environ,SST251_HISTORY_PROBE='1' if args.trace_clip else '0'))


if __name__ == '__main__':
    main()
