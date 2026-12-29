# SPDX-License-Identifier: MPL-2.0
"""Compare in-place suite assembly against independently staged package 547."""
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import shutil
import sys

here = Path(__file__).resolve().parent
service = runpy.run_path(str(here/'stage251.py'))
driver = runpy.run_path(str(here.parent/'stage-integrated251.py'))
manifest = service['audit']['manifest']
key = service['daemon']
control, trial, *sdk = map(Path, sys.argv[1:])
before, after = manifest(control), manifest(trial)
assert before.keys() == after.keys() and {k for k in before if before[k]!=after[k]} == {key}
with TemporaryDirectory() as tmp:
    tree = Path(tmp)
    (tree/key).parent.mkdir(parents=True)
    old, new = (pkg/'tree'/key for pkg in (control,trial))
    shutil.copy2(old,tree/key)
    paths = {key:before[key][0]}
    def install(binary):
        service['install'](tree,paths,binary,sdk,driver['replace'])
    def reject(binary):
        snapshot = (tree/key).read_bytes(), paths.copy()
        try:
            install(binary)
        except ValueError:
            assert snapshot == ((tree/key).read_bytes(), paths)
            return
        raise AssertionError('accepted unexpected service')
    reject(old)
    install(new)
    assert paths[key] == after[key][0] and (tree/key).read_bytes() == new.read_bytes()
    assert (tree/key).stat().st_mode == new.stat().st_mode
    reject(new)
print('private service matches independently verified package, old and repeated writes rejected')
