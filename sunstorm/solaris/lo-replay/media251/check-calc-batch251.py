# SPDX-License-Identifier: MPL-2.0
"""Exercise link assembly with the two archived 492 objects."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

batch = runpy.run_path(str(Path(__file__).with_name('calc-batch251.py')))
archive = Path(sys.argv[1])
names = [*batch['formula'], *batch['catalog']]
for case in ('spaces', 'lines', 'duplicate', 'missing', 'stale', 'unchanged', 'extra'):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        active = root/'active'
        active.mkdir()
        old, expected = [], []
        for name in names:
            src = active/name
            if name in batch['formula']:
                src.write_bytes((archive/name).read_bytes())
                dest = root/'completion/fixed'/name
            else:
                src.write_bytes(name.encode())
                dest = root/'catalog/trial'/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            change = name in batch['changed']
            dest.write_bytes(src.read_bytes() + (b'+' if change else b''))
            old.append(str(src))
            expected.append(str(dest if change else src))
        sep = '\n' if case == 'lines' else ' '
        listing = active/'libsclo.so.list'
        order = active/'libsclo.so.ld'
        def script(paths):
            return ''.join('  '+p+'(.text.'+s+')\n' for p in paths for s in ('a','b'))
        listing.write_text(sep.join(old + old[:1] if case == 'duplicate' else old)+'\n')
        order.write_text(script(old[:2] if case == 'missing' else old))
        if case == 'stale':
            (active/'input.o').write_bytes(b'stale')
        if case == 'unchanged':
            (root/'catalog/trial/funcdesc.o').write_bytes(b'funcdesc.o')
        if case == 'extra':
            (root/'catalog/trial/cellsh1.o').write_bytes(b'changed')
        result = root/'isolated-isolated'
        try:
            batch['assemble'](active, root)
        except ValueError:
            if case in ('spaces', 'lines') or result.exists():
                raise
        else:
            if case not in ('spaces', 'lines'):
                raise ValueError(('accepted invalid input', case))
            assert (result/listing.name).read_text() == sep.join(expected)+'\n'
            assert (result/order.name).read_text() == script(expected)
            assert listing.read_text() == sep.join(old)+'\n'
            assert order.read_text() == script(old)
            assert len((root/'objects.tsv').read_text().splitlines()) == len(batch['changed'])
        print(case, 'passed')
