"""Check the compact-break Calc links before the ordinary private-table pass."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
Elf = runpy.run_path(str(here/'symbol-layout251.py'))['Elf']
Image = runpy.run_path(str(here/'check-program251.py'))['Image']
erase = b'_ZNSt8_Rb_treeIllSt9_IdentityIlESt4lessIlESaIlEE12_M_erase_auxESt23_Rb_tree_const_iteratorIlES7_'
library = 'libsclo.so'
installed = Path('libreoffice/program')/library


def interface(path):
    obj = Elf(path.read_bytes())
    return Counter((name, info, vis, bool(idx), size if info & 15 == 1 else 0)
                   for name, (_, _, size, info, vis, idx) in zip(obj.names, obj.sy)
                   if name and info >> 4)


def verify(tree, original, updated, private, candidate):
    # These two links differ only in visibility of package-local tables.
    # Check the break change independently on each side of that pass.
    if interface(tree/installed) != interface(original/library):
        raise ValueError('wrong Calc package control')
    for old, new in [(original, updated), (private, candidate)]:
        before, after = old/library, new/library
        a, b = interface(before), interface(after)
        if (Image(before).needed != Image(after).needed or b-a or
                a-b != Counter({(erase, 34, 0, True, 0): 1})):
            raise ValueError(('unexpected Calc interface change', old, new))
    for path in tree.rglob('*'):
        if path.is_symlink():
            raise ValueError(path)
        if path.is_file() and path != tree/installed and erase in path.read_bytes():
            raise ValueError(('other user of the weak range erase', path))
    print('both Calc links dropped only the unused weak range erase')


if __name__ == '__main__':
    verify(*(Path(s) for s in sys.argv[1:]))
