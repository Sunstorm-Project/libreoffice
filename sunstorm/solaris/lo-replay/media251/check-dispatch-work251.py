# SPDX-License-Identifier: MPL-2.0
"""Compare the pinned and transformed methods in the same host fixtures."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


def methods(src, recipe, revised):
    signatures = {
        'msgpool': ('void SfxSlotPool::RegisterInterface(', 'OUString SfxSlotPool::SeekGroup(',
                    'const SfxSlot* SfxSlotPool::SeekSlot(', 'const SfxSlot* SfxSlotPool::NextSlot('),
        'objface': ('const SfxSlot* SfxInterface::GetSlot( const OUString&',),
        'itemprop': ('const SfxItemPropertyMapEntry* SfxItemPropertyMap::getByName(',),
        'itemset': ('SfxItemState SfxItemSet::GetItemState_ForIter(',
                    'SfxItemState SfxItemSet::GetItemState_ForWhichID(',
                    'bool SfxItemSet::HasItem(', 'bool SfxItemSet::Set\n(')}
    for stem, transform in recipe['units'].items():
        text = (src/(stem + '.cxx')).read_text()
        if revised:
            text = transform(text)
        for tag in signatures[Path(stem).name]:
            start = text.index(tag)
            yield text[start:text.index('\n}', start)+2]


def check(source):
    here = Path(__file__).resolve().parent
    recipe = runpy.run_path(str(here/'dispatch-work251.py'))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for revised in (False, True):
            (root/'methods.inc').write_text('\n'.join(methods(source, recipe, revised)))
            exe = root/'check'
            subprocess.run(['clang++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-fsanitize=address,undefined', '-I'+tmp, str(here/'check-dispatch-work251.cxx'),
                            '-o', exe], check=True)
            subprocess.run([exe, 'new' if revised else 'old'], check=True)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
