# SPDX-License-Identifier: MPL-2.0
"""Install the separately linked Solaris wait policy into a private SS2 package."""
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory

audit = runpy.run_path(str(Path(__file__).resolve().parents[1]/'check-program251.py'))
require = audit['require']
program = Path('libreoffice/program')
daemon = program/'prngd'
control = '163c39895152900bbbed08e9c3dda95458d343e29de3ae1408e34a202fc3b616'
trial = '493c07805f2619355de5ec9ddb2a88714e81290fac4586d82396c920f9f2aaf5'


def verify(installed, binary, sdk):
    require(sha256(installed.read_bytes()).hexdigest() == control
            and installed.stat().st_mode & 0o100, 'review installed helper')
    require(sha256(binary.read_bytes()).hexdigest() == trial, 'review wait policy build')
    original, updated = [audit['Image'](f) for f in (installed, binary)]
    for field in ('needed', 'refs', 'weak_refs', 'defs'):
        require(getattr(original,field) == getattr(updated,field), ('unexpected helper ABI',field))
    providers = {}
    for name in updated.needed:
        path = next((d/name for d in sdk if (d/name).is_file()), None)
        require(path is not None, name)
        providers[name] = audit['Image'](path)
    require(not updated.refs.difference(*(p.defs for p in providers.values())), 'unresolved helper import')


def install(tree, paths, binary, sdk, replace):
    require(paths.get(daemon) == control, 'unexpected private helper input')
    verify(tree/daemon, binary, sdk)
    replace(tree, paths, daemon, binary.read_bytes())
    require(paths[daemon] == trial, 'unexpected installed wait policy')


def stage(source, binary, target, *sdk):
    require(not target.exists() and not target.is_symlink() and sdk, 'fresh output and SDK required')
    files = audit['manifest'](source)
    require(files[daemon][0] == control and files[daemon][1] & 0o100, 'review installed helper')
    verify(source/'tree'/daemon, binary, sdk)
    with TemporaryDirectory(dir=target.parent) as scratch:
        root = Path(scratch)/'final'
        shutil.copytree(source,root,symlinks=True)
        shutil.copyfile(binary,root/'tree'/daemon)
        manifest = root/'SHA256SUMS'
        manifest.write_text(manifest.read_text().replace(control+'  '+str(daemon),trial+'  '+str(daemon)))
        files[daemon] = (trial,files[daemon][1])
        require(files == audit['manifest'](root),'unrelated file or mode changed')
        audit['check'](root/'tree',sdk)
        root.rename(target)
    print(len(files),'files verified, only',daemon,'changed')


if __name__ == '__main__':
    stage(*map(Path,sys.argv[1:]))
