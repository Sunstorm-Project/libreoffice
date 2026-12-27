# SPDX-License-Identifier: MPL-2.0
"""Check both style consumers and first-profile directory preservation."""
from pathlib import Path
import runpy
import sys
import tarfile
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('table-presets251.py')))
legacy = api['legacy']
package = Path(sys.argv[1])
paths = {Path(k):v for v,k in (line.split('  ',1) for line in
                               (package/'SHA256SUMS').read_text().splitlines())}
files = {p:package/'tree'/p for p in paths}


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


for key in [legacy,*api['styles']]:
    reject(api['select'],{**files,key:Path(__file__)})
api['select'](files)
assert set(paths)-set(files)=={legacy}
del paths[legacy]
with tempfile.TemporaryDirectory() as tmp:
    tree = Path(tmp)/'tree'
    tree.mkdir()
    for folder in ['share','program']:
        (tree/'libreoffice').mkdir(exist_ok=True)
        (tree/'libreoffice'/folder).symlink_to((package/'tree/libreoffice'/folder).resolve())
    api['verify'](tree,paths)
    assert (tree/legacy.parent).is_dir() and not (tree/legacy).exists()
    with tarfile.open(Path(tmp)/'seed.tar','w',format=tarfile.USTAR_FORMAT) as t:
        t.add(tree/'libreoffice/presets',arcname='lo37/libreoffice/presets')
    with tarfile.open(Path(tmp)/'seed.tar') as t:
        assert t.getmember('lo37/'+str(legacy.parent)).isdir()
    for directory in ['share','program']:
        (tree/'libreoffice'/directory).unlink()
    for key in api['styles']:
        (tree/key).parent.mkdir(parents=True)
        (tree/key).write_bytes(files[key].read_bytes())
    exe = Path('libreoffice/program/soffice.bin')
    (tree/exe).parent.mkdir()
    reduced = {p:paths[p] for p in [exe,*api['styles']]}
    (tree/exe).write_bytes(b'/calc/tablestyles.xml')
    reject(api['verify'],tree,reduced)
    (tree/exe).write_bytes(b'/calc/tablestyles.xml\0/svx/tablestyles.xml')
    other = exe.with_name('liboptional.so')
    for encoding in ['ascii','utf-16be','utf-16le']:
        (tree/other).write_bytes('AutoTbl.fmt'.encode(encoding))
        reject(api['verify'],tree,{**reduced,other:'probe'})
    api['verify'](tree,reduced)
print('checked linked style paths, old reader rejection and empty USTAR config directory')
