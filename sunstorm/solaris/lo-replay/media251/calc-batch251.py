# SPDX-License-Identifier: MPL-2.0
"""Build catalogue and completion together against the active Calc link."""
from hashlib import sha256
from pathlib import Path
import argparse
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
formula = {
    'input.o': 'b9495a1917948f97337715ea2b4046a08fa560c81bd931ab5f6272f143e30dde',
    '0-67-formula-global251.o': 'eae53db334084ecb25eddeb053ce570bd3b7a7b6b3ac71d09cff3a3eb084235e',
}
catalog = ('funcdesc.o', 'addincol.o', 'cellsh1.o')
changed = {'funcdesc.o', 'input.o', 'addincol.o', '0-67-formula-global251.o'}


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def assemble(active, work):
    listing = (active/'libsclo.so.list').read_text()
    order = (active/'libsclo.so.ld').read_text()
    objects = [Path(item) for item in listing.split()]
    rows = []
    for name in (*formula, *catalog):
        old, = [obj for obj in objects if obj.name == name]
        before = digest(old)
        if name in formula and before != formula[name]:
            raise ValueError(('unexpected 492 input', old))
        folder = 'completion/fixed' if name in formula else 'catalog/trial'
        new = work/folder/name
        after = digest(new)
        if (before != after) != (name in changed):
            raise ValueError(('unexpected object identity', name))
        if name not in changed:
            continue
        if not old.is_absolute() or re.search(r'[\s()]', str(new)):
            raise ValueError(('unsafe linker path', old, new))
        # Each object appears once in the list but can own many sections.
        token = r'(?<!\S)' + re.escape(str(old))
        listing, count = re.subn(token + r'(?=\s|$)', lambda _: str(new), listing)
        order, sections = re.subn(token + r'(?=\s*\()', lambda _: str(new), order)
        if count != 1 or not sections or str(old) in order or str(new) in map(str,objects):
            raise ValueError(('inconsistent link inputs', old, count, sections))
        rows.append((before, after, str(old), str(new), str(sections)))
    target = work/'isolated-isolated'
    target.mkdir()
    (target/'libsclo.so.list').write_text(listing)
    (target/'libsclo.so.ld').write_text(order)
    (work/'objects.tsv').write_text(''.join('\t'.join(row)+'\n' for row in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('modules', 'details', 'live', 'prior434', 'active492', 'work'):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    args.work.mkdir()
    completion = args.work/'completion'
    completion.mkdir()
    subprocess.run([sys.executable, '-IB', here/'calc-addin-build251.py',
                    args.modules, args.details, args.work/'catalog'], check=True)
    subprocess.run([sys.executable, '-IB', here/'calc-suggestions-build251.py',
                    '--objects-only', args.live, here, args.prior434],
                   cwd=completion, check=True)
    assemble(args.active492, args.work)
