"""Place live SPARC literal owners using phase masks aggregated across copies."""
from collections import defaultdict
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
literals = runpy.run_path(str(here/'literal-order251.py'))
constants = runpy.run_path(str(here/'phase-constants251.py'))


def plan(base, masks, files):
    _, live = literals['scan'](base, files)
    profile = defaultdict(int)
    for line in masks.read_text().splitlines():
        value, name = line.split()
        mask = int(value)
        if not mask or mask & ~0xfffffffe:
            raise ValueError('invalid phase mask')
        key = '.rodata.' + name
        if key in live:
            profile[key] |= mask
    original = (base/files[1]).read_text()
    head, tail = original.split('.rodata : {\n')
    if not tail.endswith('}\n') or not profile:
        raise ValueError('missing placement information')
    old = tail[:-2].splitlines()
    rank = sorted(profile, key=lambda k: (-profile[k].bit_count(), profile[k], live[k][0]))
    selectors = [f'  {live[k][2]}({k})' for k in rank]
    placed = set(selectors)
    missing = placed.difference(old)
    if not missing or len(placed) != len(selectors):
        raise ValueError('no missing owners or duplicate selectors')
    # Keep every unrelated section and discarded-copy rule in its original order.
    lines = selectors + [line for line in old if line not in placed]
    if len(lines) != len(old) + len(missing):
        raise ValueError('duplicate placement in original')
    return (head+'.rodata : {\n'+'\n'.join(lines)+'\n}\n', rank, len(missing))


def run(image, base, masks, out, verify=False):
    files = literals['paths'](image)
    order, keys, count = plan(base, masks, files)
    selected = ''.join(key+'\n' for key in keys)
    print(base, len(keys), 'active owners, added', count, flush=True)
    for path, data in ((out/files[1], order), (out/files[3], selected)):
        if verify:
            if path.read_text() != data:
                raise ValueError('plan differs from input')
        else:
            with path.open('x') as stream:
                stream.write(data)
    if verify:
        literals['verify'](base, out, files)
        binary = 'core' if image == 'libsofficeapp.so' else image
        constants['compare'](base/binary, out/binary, masks, strict=True)


if __name__ == '__main__':
    mode, image, *args = sys.argv[1:]
    if mode not in ('prepare', 'verify'):
        raise ValueError(mode)
    run(image, *map(Path, args), verify=mode == 'verify')
