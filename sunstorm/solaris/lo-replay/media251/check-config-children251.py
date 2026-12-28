# SPDX-License-Identifier: MPL-2.0
"""Run generated child ownership, enumeration and commit paths on a small provider."""
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent


def extract(text, name):
    start = text.index(name)
    return text[start:text.index('\n}',start)+2]


def check(src,root):
    for name in ('access.cxx','childaccess.cxx','access.hxx'):
        shutil.copyfile(src/name,root/name)
    a = root/'access.cxx'
    a.write_text(runpy.run_path(str(here/'config-leaves251.py'))['transform'](a.read_text()))
    runpy.run_path(str(here/'config-children251.py'))['apply'](root)
    header = (root/'access.hxx').read_text()
    code = a.read_text()
    body = (here/'check-config-children251.cxx').read_text()
    parts = {
        'MAP':(src/'config_map.hxx').read_text().split('struct LengthContentsCompare')[1],
        'FIELDS':header[header.index('    struct WeakChildren251'):header.index('    struct Listeners251')],
        'METHODS':'\n'.join(extract(code,n) for n in (
            'Access::ModifiedChildren& Access::editChildren251(',
            'Access::ModifiedChildren::value_type const* Access::change251(',
            'void Access::releaseChild(',
            'rtl::Reference< ChildAccess > Access::getModifiedChild(',
            'css::uno::Sequence< OUString > Access::getElementNames(',
            'bool Access::isAllChildrenEmpty(',
            'void Access::commitChildChanges(',
            'rtl::Reference<ChildAccess> Access::child251('))}
    for key,part in parts.items():
        assert body.count('// '+key)==1
        body = body.replace('// '+key,part)
    assert 'parent_->releaseChild(name_, this);' in (root/'childaccess.cxx').read_text()
    exe = root/'probe'
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=body,text=True,check=True)
    subprocess.run([exe],check=True)


with tempfile.TemporaryDirectory() as tmp:
    check(Path(sys.argv[1]),Path(tmp))
