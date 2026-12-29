# SPDX-License-Identifier: MPL-2.0
"""Check the SPARC desktop links, provider inventory and stale-table rejection."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'font-tags251.py'))
stage = runpy.run_path(str(here/'resident-stage251.py'))
abi = runpy.run_path(str(here/'editor-batch251.py'))['check_desktop_abi']
program, prior, control, trial = map(Path, sys.argv[1:])
provider = stage['Elf']((program/'libfontconfig-lo.so.1.16.1').read_bytes())


def damage(elf, pattern):
    data = bytearray(elf.b)
    data[elf.sec['.rodata'][4]+elf.bytes('.rodata').index(pattern)] ^= 1
    return type(elf)(bytes(data))


for name, path in [('control',control), ('trial',trial)]:
    old = prior/name/'soffice.bin'
    abi(old,path)
    removed = stage['language_transition'](program,stage['Image'](old),stage['Image'](path))
    stage['check'](len(removed)==4, 'unexpected font import set')
    exe = stage['Executable'](path.read_bytes())
    ops['verify_images'](provider,exe)
    for lib, desktop in (
        (damage(provider,b'az-az'+bytes(11)+b'\xff'*4),exe),
        (provider,damage(exe,b'ber-ma\0ku-am\0')),
        (provider,damage(exe,bytes.fromhex('02f4030f0360037b03a8')))):
        try:
            ops['verify_images'](lib,desktop)
        except ValueError:
            continue
        raise AssertionError('accepted altered language data')
    print(name,'SPARC language table, ABI and three negative checks passed')
