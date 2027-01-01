# SPDX-License-Identifier: MPL-2.0
"""Expose immutable inputs at the paths used by the archived linker scripts."""
from pathlib import Path
import shutil
import sys

# Paths resolved by the editor and startup drivers. Every component
# of these names must remain literal after realpath(), including .o files
# that the linker script selects by name. Link all unrelated subtrees.
anchors = (
    'shared508.VAK8Klc5/config',
    'tables303.Uc8NhziL/runs.o', 'formatter251.4KOWMLb4/demand/hint.o',
    'share198.03ipFELS/shared/libstdc++.so.6', 'calc315.Wpw03J9t/pre',
    'calc492.lLpML0lj/altered/isolated-isolated', 'streams438.Bahtn8zh/exact/engine-links',
    'desktop365.GucA3AC8/services.rdb', 'lo-sdk251/usr',
)
seed = Path('/seed/tmp')
root = Path('/tmp')
mode = sys.argv[1]
required = {Path(s) for s in anchors} if mode != 'build' else set()
parents = {p for entry in required for p in entry.parents}


def expose(relative):
    source, target = seed/relative, root/relative
    if relative not in required and relative not in parents:
        target.symlink_to(source)
    elif relative == Path('shared508.VAK8Klc5/config'):
        shutil.copytree(source,target,symlinks=True)
    elif source.is_dir():
        target.mkdir()
        for child in source.iterdir():
            expose(relative/child.name)
    else:
        shutil.copy2(source,target)


for folder in seed.iterdir():
    if folder.name in ('desktop251-local','motif743.e9ngZvlA'):
        continue
    if folder.name == 'check' and mode != 'build':
        continue
    expose(Path(folder.name))
for entry in required:
    if (root/entry).resolve(strict=True) != root/entry:
        raise ValueError(('changed archived path',entry))
