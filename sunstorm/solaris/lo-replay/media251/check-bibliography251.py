# SPDX-License-Identifier: MPL-2.0
"""Check real sample payloads and the native file transaction without opening a guest."""
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here/'bibliography251.py'))
reads = runpy.run_path(str(here/'../ss2-16/profile-reads251.py'))
src,tree = map(Path,sys.argv[1:])
text = recipe['adapt']((src/(recipe['stem']+'.cxx')).read_text())
assert text.count('bibliography251::provision(')==1
assert 'utl::Bootstrap::' not in text
assert text.count('paths251.SubstituteVariable(')==3
root = Path('libreoffice/presets/database')
files = {p.relative_to(tree):p for p in (tree/root).rglob('*') if p.is_file()}
prior = files.copy()
recipe['relocate'](files)
assert files[root/'evolocal.odb']==prior[root/'evolocal.odb']
assert len(files)==len(prior)+1
for leaf in recipe['presets']:
    assert root/leaf not in files
    target = Path('libreoffice/share/bibliography251')/leaf
    assert files[target]==prior[root/leaf]
    for key in (root/leaf,target):
        assert reads['file_class'](reads['traffic']['prefix']+str(key))=='database'

with TemporaryDirectory() as tmp:
    d = Path(tmp)
    exe = d/'test'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O2','-I',here,
                    '-x','c++','-','-o',exe],input='''
#include "bibliography251.hxx"
int main(int argc, char** argv) {
    return argc==3 && bibliography251::provision(argv[1],argv[2]) ? 0 : 1;
}
''',text=True,check=True)
    base = d/'libreoffice'
    folder = base/'presets/database'
    sample = base/'share/bibliography251'
    for rel,path in files.items():
        (d/rel).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(path,d/rel)
    marker = folder/recipe['marker']
    def invoke(success=True):
        result = subprocess.run([exe,base,folder])
        assert result.returncode == (0 if success else 1)
    def contents():
        return {leaf:(folder/leaf).read_bytes() for leaf in recipe['presets']}
    # A missing provider file must leave a retryable profile and no ODB.
    memo = sample/'biblio/biblio.dbt'
    memo.rename(d/'hold')
    invoke(False)
    assert marker.exists() and not (folder/'biblio.odb').exists()
    (d/'hold').rename(memo)
    processes = [subprocess.Popen([exe,base,folder]) for _ in range(4)]
    assert [p.wait() for p in processes]==[0]*4
    assert not marker.exists()
    assert contents()=={leaf:prior[root/leaf].read_bytes() for leaf in recipe['presets']}
    assert not list(folder.rglob('*.db?.*'))
    # Old profiles and user changes survive repeat use without the source.
    db = folder/'biblio/biblio.dbf'
    db.write_bytes(b'user')
    marker.write_bytes(b'1')
    invoke()
    assert db.read_bytes()==b'user'
    sample.rename(d/'removed')
    db.unlink()
    invoke()
    assert not db.exists()
    marker.write_bytes(b'1')
    db.symlink_to(d/'victim')
    (d/'victim').write_bytes(b'unrelated')
    invoke(False)
    assert (d/'victim').read_bytes()==b'unrelated'
    print('validated sample relocation, retry, concurrent lookup, preservation and repeat use')
