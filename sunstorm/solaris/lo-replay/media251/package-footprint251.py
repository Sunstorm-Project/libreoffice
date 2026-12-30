# SPDX-License-Identifier: MPL-2.0
"""Measure installed SPARC code across all providers, independent of linkage."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import struct
import sys
import tarfile


def footprint(data):
    totals = Counter(files=1, installed=len(data))
    if not data.startswith(b'\x7fELF'):
        return totals
    if data[4:7] != b'\x01\x02\x01' or struct.unpack_from('>H', data, 18)[0] not in (2, 18):
        raise ValueError('expected big-endian ELF32 SPARC')
    offset, = struct.unpack_from('>I', data, 32)
    stride, count, index = struct.unpack_from('>HHH', data, 46)
    if not offset or stride != 40 or not 0 < index < count:
        raise ValueError('missing section inventory')
    sections = list(struct.iter_unpack('>10I', data[offset:offset+count*stride]))
    start, size = sections[index][4:6]
    names = data[start:start+size]
    totals.update(elf=1, binary=len(data))
    for name, kind, flags, _, pos, size, *_ in sections:
        if kind != 8 and pos+size > len(data):
            raise ValueError('truncated ELF section')
        if flags & 2 and kind != 8:  # SHF_ALLOC, excluding SHT_NOBITS
            totals['allocated_file'] += size
            if flags & 4:  # SHF_EXECINSTR
                totals['code'] += size
            label = names[name:names.index(b'\0', name)].decode()
            if label in ('.text', '.dynstr', '.dynsym', '.rodata', '.plt'):
                totals[label] += size
    return totals


def inventory(path):
    if path.is_dir():
        manifest = (path/'SHA256SUMS').read_bytes()
        print(path.name, sha256(manifest).hexdigest())
        root = path/'tree'
        expected = {name: digest for digest, name in
                    (row.split('  ', 1) for row in manifest.decode().splitlines())
                    if name.startswith('libreoffice/')}
        files = {str(f.relative_to(root)) for f in (root/'libreoffice').rglob('*')
                 if not f.is_symlink() and f.is_file()}
        if files != expected.keys():
            raise ValueError(files ^ expected.keys())
        for name in sorted(files):
            data = (root/name).read_bytes()
            if sha256(data).hexdigest() != expected[name]:
                raise ValueError(name)
            yield name, footprint(data)
    else:
        digest = sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024**2), b''):
                digest.update(block)
        if digest.hexdigest() != Path(str(path)+'.sha256').read_text().split()[0]:
            raise ValueError(path)
        print(path.parent.name, digest.hexdigest())
        with tarfile.open(path, 'r|gz') as archive:
            for item in archive:
                if item.isfile() and item.name.startswith('libreoffice/'):
                    yield item.name, footprint(archive.extractfile(item).read())


def report(path):
    result = Counter()
    seen = set()
    for name, values in inventory(path):
        if name in seen:
            raise ValueError(name)
        seen.add(name)
        result.update(values)
        if Path(name).name in ('soffice.bin', 'libsofficeapp.so', 'libsclo.so',
                               'libswlo.so', 'libsdlo.so'):
            result[Path(name).name] += values['code']
    if not result['code']:
        raise ValueError('empty executable inventory')
    return result


if __name__ == '__main__':
    base, trial = map(report, map(Path, sys.argv[1:]))
    for key in sorted(base.keys() | trial.keys()):
        print(f'{key:18} {base[key]:12} {trial[key]:12} {trial[key]-base[key]:+12}')
