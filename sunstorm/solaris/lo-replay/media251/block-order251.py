"""Build a private GNU ld section-order fragment from matched SS2 block entries."""
import argparse
import hashlib
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
import re
import struct
import subprocess


def sections(path):
    image = path.read_bytes()
    if image[:6] != b'\x7fELF\x01\x02' or struct.unpack_from('>H', image, 18)[0] != 2:
        raise ValueError(path)
    offset, = struct.unpack_from('>I', image, 32)
    stride, count, strings = struct.unpack_from('>HHH', image, 46)
    if stride != 40 or strings >= count:
        raise ValueError(path)
    headers = list(struct.iter_unpack('>10I', image[offset:offset+count*stride]))
    base = headers[strings][4]
    names = [image[base+h[0]:image.index(0, base+h[0])].decode() for h in headers]
    return image, headers, names


def functions(path, expected=None, *, binding=False):
    image, headers, names = sections(path)
    idx = names.index('.text')
    text = headers[idx]
    if expected is not None:
        off, size = text[4:6]
        signature = hashlib.sha256(image[off:off+size]).hexdigest()
        if expected != ['text_sha256', signature, str(off), str(size)]:
            raise ValueError('traced .text differs from reference ELF')
    table = headers[names.index('.symtab')]
    strings = headers[table[6]][4]
    for start, addr, length, info, _, section in struct.iter_unpack(
            '>IIIBBH', image[table[4]:table[4]+table[5]]):
        if section != idx or info & 15 != 2 or not length:
            continue
        name = image[strings+start:image.index(0, strings+start)].decode()
        pos = addr-text[3]+text[4]
        if not text[4] <= pos < pos+length <= text[4]+text[5]:
            raise ValueError(name)
        if binding:
            yield name, pos, length, info >> 4
        else:
            yield name, pos, length


def weights(elf, trace):
    # Count distinct observed phase bits, not block lengths or loop iterations.
    entries = defaultdict(int)
    with trace.open() as f:
        expected = f.readline().split()
        if f.readline().split() != ['file_offset','block_bytes','entries','phase_mask']:
            raise ValueError('unexpected block header')
        for line in f:
            offset, size, count, mask = line.split()
            if int(size) < 4 or int(count) < 1:
                raise ValueError(line)
            entries[int(offset)] |= int(mask, 16) & 0xfffffffe
    positions = sorted(entries)
    symbols = list(functions(elf, expected))
    counts = Counter(name for name, _, _ in symbols)
    result = {}
    for name, start, size in symbols:
        if counts[name] != 1:
            continue
        mask = 0
        for i in range(bisect_left(positions,start), bisect_left(positions,start+size)):
            mask |= entries[positions[i]]
        if mask:
            result[name] = (mask, start)
    return result


def inputs(changes, archives):
    for row in changes.read_text().splitlines():
        _, obj = row.split()
        if not re.fullmatch(r'[/A-Za-z0-9_.+-]+', obj):
            raise ValueError(obj)
        yield obj, Path(obj)
    for archive in archives:
        if not archive.is_absolute() or not re.fullmatch(r'[/A-Za-z0-9_.+-]+', str(archive)):
            raise ValueError(archive)
        ar = 'sparc-sun-solaris2.7-ar'
        members = subprocess.check_output([ar, 't', archive], text=True).splitlines()
        if not members or len(set(members)) != len(members):
            raise ValueError('missing or ambiguous archive members')
        for member in members:
            if not re.fullmatch(r'[A-Za-z0-9_+.][A-Za-z0-9_.+-]*[.]o', member):
                raise ValueError(member)
            path = archive.parent/member
            if path.read_bytes() != subprocess.check_output([ar, 'p', archive, member]):
                raise ValueError('object differs from archive member '+member)
            yield str(archive)+':'+member, path


def make_order(changes, scores, archives=()):
    records = []
    for obj, path in inputs(changes, archives):
        _, headers, names = sections(path)
        for header, section in zip(headers, names):
            if not section.startswith('.text.') or not header[2] & 4 or not header[5]:
                continue
            name = section[6:]
            if name not in scores or not re.fullmatch(r'[A-Za-z0-9_.$]+', name):
                continue
            mask, pos = scores[name]
            records.append((-mask.bit_count(), mask, pos, obj, section))
    if not records:
        raise ValueError('no matched split sections')
    for _, _, _, obj, section in sorted(records):
        print('  '+obj+'('+section+')')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('elf', type=Path, help='unstripped reference from the exact traced link')
    parser.add_argument('trace', type=Path, help='executed251.py output for that binary')
    parser.add_argument('changes', type=Path, help='changes.tsv in the target build')
    parser.add_argument('--archive', type=Path, action='append', default=[])
    args = parser.parse_args()
    make_order(args.changes, weights(args.elf, args.trace), args.archive)
