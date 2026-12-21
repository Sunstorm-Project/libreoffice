# SPDX-License-Identifier: MPL-2.0
"""Compare complete installations and exercise SS2 input and write guards."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile

stage = runpy.run_path(str(Path(__file__).with_name('stage-integrated251.py')))
check = stage['require']


def reject(expected, fn, *args):
    try:
        fn(*args)
    except ValueError as e:
        check(e.args == (expected,), ("unexpected rejection", e))
        return
    raise ValueError('accepted invalid package or inputs')


def guards(tmp):
    root = tmp/'inputs'
    root.mkdir()
    parse = stage['arguments']
    command = ['ss2', str(root), str(tmp/'result'), str(tmp/'sdk')]
    reject("config_extensions.h", parse, command)
    reject('keep package output outside the input tree', parse, ['ss2', str(root), str(root/'inside'), str(tmp/'sdk')])
    (root/'stale').symlink_to(tmp/'outside')
    reject(root/'stale', parse, command)
    package = tmp/'test'
    tree = package/'tree'
    tree.mkdir(parents=True)
    key = Path('a')
    target = tree/key
    target.write_bytes(b'initial')
    paths = {key:sha256(b'initial').hexdigest()}
    update = stage['replace']
    update(tree, paths, key, b'updated')
    check(paths[key] == sha256(b'updated').hexdigest(), 'wrong output hash')
    manifest = stage['audit']['manifest']
    (package/'SHA256SUMS').write_text(paths[key]+'  a\n')
    manifest(package)
    target.write_bytes(b'unrelated')
    reject(key, update, tree, paths, key, b'replaced')
    reject(key, manifest, package)
    check(target.read_bytes() == b'unrelated', 'overwrote unrelated change')
    target.write_bytes(b'updated')
    (tree/'second').hardlink_to(target)
    reject(key, update, tree, paths, key, b'replaced')
    reject('package inventory', manifest, package)
    reject(Path("second"), update, tree, paths, Path('second'), b'replaced')
    check(target.read_bytes() == b'updated', 'modified shared input')


if __name__ == '__main__':
    control, trial = map(Path,sys.argv[1:])
    with tempfile.TemporaryDirectory() as name:
        guards(Path(name).resolve())
    a,b = map(stage['audit']['manifest'], (control,trial))
    check(a and a == b, 'different package files or modes')
    check((control/'SHA256SUMS').read_bytes() == (trial/'SHA256SUMS').read_bytes(),
          'manifest ordering changed')
    print(len(a),'matching files, modes and manifest, staging guards passed')
