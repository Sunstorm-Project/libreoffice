"""Locate SPARC block entries in a matching ELF. Report candidate offsets only.

The trace has no process IDs. A hit confirms the same instruction bytes
at the inferred virtual address. Short identical blocks can be ambiguous.
Never use the number of translated bytes as executed instruction counts.
"""
import argparse
import hashlib
from collections import defaultdict
from pathlib import Path
import struct
import sys


def fingerprint(data):
    h = 14695981039346656037
    for byte in data:
        h = ((h ^ byte) * 1099511628211) & 0xffffffffffffffff
    return h


def code(path):
    return code_bytes(path.read_bytes())


def code_bytes(b):
    if b[:6] != b'\x7fELF\x01\x02' or struct.unpack_from('>H', b, 18)[0] != 2:
        raise ValueError('expected SPARC ELF32')
    off, = struct.unpack_from('>I', b, 32)
    size, n, idx = struct.unpack_from('>HHH', b, 46)
    if size != 40 or idx >= n:
        raise ValueError('invalid section header')
    headers = list(struct.iter_unpack('>10I', b[off:off+n*size]))
    table = headers[idx][4]
    section, = [s for s in headers if b.startswith(b'.text\0', table+s[0])]
    address, offset, length = section[3:6]
    if not section[2] & 4 or offset + length > len(b):
        raise ValueError('invalid text section')
    return address, offset, b[offset:offset+length]


def records(path):
    with path.open() as stream:
        for i, line in enumerate(stream):
            fields = line.split()
            if fields[0] == 'end':
                if fields != ['end', str(i), '0'] or stream.read():
                    raise ValueError('incomplete or overflowing trace')
                return
            pc, size, prefix, digest, count, mask = fields
            yield (int(pc, 16), int(size), int(prefix, 16), int(digest, 16),
                   int(count), int(mask, 16))
    raise ValueError('missing final counters')


def infer(path, address, text):
    return infer_records(records(path),address,text)


def infer_records(rows, address, text):
    # Sample one 16-byte prefix every 64 bytes. Count distinct supporting
    # pages only for prefixes unique at that offset within a 4 KiB page.
    index = {}
    for i in range(-address % 64, len(text)-15, 64):
        key = ((i+address) % 4096, fingerprint(text[i:i+16]))
        index[key] = None if key in index else i
    votes = defaultdict(set)
    for pc, n, prefix, _, _, mask in rows:
        if n < 16 or pc % 64 or not mask & ~1:
            continue
        pos = index.get((pc % 4096, prefix))
        if pos is not None:
            votes[pc-pos-address].add(pos//4096)
    bases = sorted(b for b, pages in votes.items() if b >= 0 and len(pages) >= 8)
    if not bases:
        raise ValueError('insufficient independent matching pages')
    for base in bases:
        print(hex(base), len(votes[base]), 'supporting pages', file=sys.stderr)
    return bases


def matches(path, address, text, bases):
    for pc, n, _, digest, count, mask in records(path):
        if not mask & ~1:
            continue
        candidates = []
        for base in bases:
            pos = pc - base - address
            if 0 <= pos <= len(text)-n and fingerprint(text[pos:pos+n]) == digest:
                candidates.append(pos)
        if len(candidates) == 1:
            yield candidates[0], n, count, mask


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('trace', type=Path)
    parser.add_argument('elf', type=Path)
    args = parser.parse_args()
    address, offset, text = code(args.elf)
    bases = infer(args.trace, address, text)
    print('text_sha256', hashlib.sha256(text).hexdigest(), offset, len(text))
    print('file_offset block_bytes entries phase_mask')
    for pos, n, count, mask in matches(args.trace, address, text, bases):
        print(offset+pos, n, count, hex(mask))
