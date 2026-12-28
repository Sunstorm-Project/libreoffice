# SPDX-License-Identifier: MPL-2.0
"""Prepare provider-only indexes for the private SS2 shared runtime."""
from pathlib import Path
import runpy

idx = runpy.run_path(str(Path(__file__).with_name('definition-index251.py')))
check = idx['check']
program = Path('libreoffice/program')

# Shared across all three editors in the measured UFS workload. Account for
# both the launcher's SAL and the private copy used by the setup tools.
providers = (
    'libuno_sal.so.3', 'libuno_salhelpergcc3.so.3',
    'libuno_cppu.so.3', 'libuno_cppuhelpergcc3.so.3', 'libgcc3_uno.so',
    'libucb1.so', 'libucpfile1.so', 'libpackage2.so', 'libxstor.so',
    'libi18nlangtag.so', 'liblocaledata_en.so',
    'libpixman-1.so.0', 'libfontconfig-lo.so.1.16.1',
    'libXrender.so.1', 'libx251.so', 'libsolcompat.so.1',
)
paths = (*(program/name for name in providers), Path('pipewake/libuno_sal.so.3'))


def prepare(root):
    for rel in paths:
        target = root/rel
        check(not target.is_symlink() and target.is_file() and
              target.stat().st_nlink == 1 and target.resolve().is_relative_to(root.resolve()), rel)
        old = idx['Elf'](target.read_bytes())
        new, count = idx['generate'](old)
        check(count > 0, ('expected unindexed support library', rel))
        print(rel, count, 'import-only entries bypassed')
        yield rel, new.b


def prioritize(root):
    """Rank the installed, import-filtered chains using the actual desktop too."""
    priority = runpy.run_path(str(Path(__file__).with_name('lookup-priority251.py')))
    runtime = runpy.run_path(str(Path(__file__).with_name('resident-probes251.py')))
    callers = priority['clients'](root/program)
    main = runtime['main']
    exe = runtime['stage']['Executable']((root/program/main).read_bytes())
    callers[main] = [(exe.names[i], bool(exe.sy[i][-1]), i in exe.now)
                     for i in sorted(exe.now | exe.plt)]
    for rel in paths:
        before = idx['Elf']((root/rel).read_bytes())
        pack = rel.name in ('libuno_sal.so.3','libpackage2.so','libuno_cppuhelpergcc3.so.3')
        after = priority['ordered'](before,rel.name,callers,pack_provider=pack)
        if before.b != after.b:
            yield rel,after.b


def tables(root):
    result = {}
    for rel in paths:
        image = idx['Elf']((root/rel).read_bytes())
        result[rel] = {k:image.bytes(k) for k in image.sec if
                       k in ('.hash','.dynsym','.dynstr') or k.startswith('.gnu.version')}
    return result
