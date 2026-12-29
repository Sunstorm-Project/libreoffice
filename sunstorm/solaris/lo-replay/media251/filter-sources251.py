# SPDX-License-Identifier: MPL-2.0
"""Build every filter cache consumer against the same private row layout."""
from pathlib import Path
import shutil
import subprocess
import sys

media = Path(__file__).resolve().parent
folder = Path('filter/source/config/cache')


def generate(src, work):
    shutil.copytree(src/folder, work/folder)
    for script in (media.parent/'filter-storage.py', media/'filter-named251.py',
                   media/'filter-entry251.py', media/'filter-detect251.py'):
        subprocess.run([sys.executable,'-B',script,work],check=True)


if __name__=='__main__':
    generate(*map(Path,sys.argv[1:]))
