# SPDX-License-Identifier: MPL-2.0
"""Bind a 64 MiB SS2 execution profile to the installed desktop and UFS proof."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

code = runpy.run_path(str(Path(__file__).with_name('executed251.py')))['code']
desktop = 'libreoffice/program/soffice.bin'


def digest(path):
    h = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def identity(elf):
    low, offset, text = code(elf)
    high = low + len(text)
    if not 0 < low < high < 2**32 or (low | high | offset) % 4:
        raise ValueError('invalid SPARC text bounds')
    return dict(low=low, high=high, offset=offset, text=sha256(text).hexdigest())


def prepare(package, proof, base, plugin):
    manifest = package/'SHA256SUMS'
    elf = package/'tree'/desktop
    expected, = [line.split('  ',1)[0] for line in manifest.read_text().splitlines()
                 if line.split('  ',1)[-1] == desktop]
    if digest(elf) != expected:
        raise ValueError('desktop differs from package manifest')
    values = {}
    for line in proof.read_text().splitlines():
        stamp, path = line.split('  ',1)
        key = Path(path).name
        if key in values:
            raise ValueError('duplicate UFS evidence')
        values[key] = stamp
    for item in (manifest, proof.parent/'map.tsv', base):
        if values.get(item.name) != digest(item):
            raise ValueError('UFS evidence mismatch for '+item.name)
    if not plugin.is_absolute() or not plugin.is_file() or not plugin.stat().st_size:
        raise ValueError('expected absolute execution plugin path')
    if any(c in str(plugin) for c in ',\r\n'):
        raise ValueError('ambiguous plugin path')
    return dict(image=identity(elf), desktop=expected, manifest=values[manifest.name],
                disk=values[base.name], blockmap=values['map.tsv'], plugin=digest(plugin))


def verify(vm, reference):
    record = json.loads((vm/'text-profile251.json').read_text())
    if record['image'] != identity(reference):
        raise ValueError('execution profile does not match reference text')
    if (vm/'test-mode.txt').read_text().splitlines() != [
            'ram_MiB=64', 'role=ui-development', 'disk_bytes_per_second=4194304',
            'instrumentation=executed251']:
        raise ValueError('wrong execution profile mode')
    return record


def arguments(plugin, record):
    if record.get('counts_only'):
        # Executed251's two-argument mode keeps the block counts and
        # omits the independent, bounded desktop locality window stream.
        return f"{plugin},out=blocks52,phase=phase52"
    image = record['image']
    return (f"{plugin},out=blocks52,phase=phase52,windows=visits327,"
            f"low={image['low']:x},high={image['high']:x}")


if __name__ == '__main__':
    package, proof, base, plugin = map(Path, sys.argv[1:])
    record = prepare(package, proof, base, plugin)
    counts = os.environ.get('SS2_TEXT_COUNTS_ONLY','0')
    if counts not in ('0','1'):
        raise ValueError('SS2_TEXT_COUNTS_ONLY must be 0 or 1')
    if counts=='1':
        record['counts_only']=True
    with Path('text-profile251.json').open('x') as out:
        print(json.dumps(record, sort_keys=True), file=out)
    print(arguments(plugin, record))
