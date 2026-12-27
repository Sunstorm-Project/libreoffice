# SPDX-License-Identifier: MPL-2.0
"""Run extracted rename code and storage operations with host sanitizers."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])
overlay = runpy.run_path(str(here/'xstor-children251.py'))['overlay']
with TemporaryDirectory() as scratch:
    out = Path(scratch)/'active'
    overlay(src, out, {p.name:p for p in src.glob('*.cxx')})
    for folder in (src, out):
        trial = folder == out
        text = (folder/'xstorage.cxx').read_text()
        a = text.index('            auto& children =' if trial else
                       '            auto mapIt = m_pImpl->m_aChildrenMap.find(aElementName);')
        b = text.index('            m_pImpl->m_bIsModified', a)
        helper = ''
        if trial:
            i = text.index('template<typename Map>\nstatic auto childName251')
            helper = text[i:text.index('\n}',i)+2]
        (out/'rename.inc').write_text(text[a:b])
        (out/'lookup.inc').write_text(helper)
        flags = ['-DTRIAL'] if trial else []
        subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        *flags,'-I'+str(out), here/'check-xstor-children251.cxx',
                        '-o',out/'check'], check=True)
        subprocess.run([out/'check'],check=True)
