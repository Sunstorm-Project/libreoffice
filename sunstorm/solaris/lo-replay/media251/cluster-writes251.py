"""Cluster input sections actually written by the Solaris runtime linker."""
from pathlib import Path
import re
import struct
import sys


def relocations(path):
    data = path.read_bytes()
    if data[:6] != b'\x7fELF\x01\x02' or data[16:20] != b'\x00\x02\x00\x02':
        raise ValueError('expected SPARC executable')
    offset = struct.unpack_from('>I', data, 32)[0]
    step, count, table = struct.unpack_from('>HHH', data, 46)
    if step != 40:
        raise ValueError(step)
    sections = list(struct.iter_unpack('>10I', data[offset:offset+step*count]))
    def text(pos):
        return data[pos:data.index(0, pos)].decode()
    area, = [s for s in sections if text(sections[table][4]+s[0]) == '.data.rel.ro']
    lo, hi = area[3], area[3]+area[5]
    result = {}
    for s in sections:
        if s[1] != 4 or not (s[2] & 2):
            continue
        for addr, info, add in struct.iter_unpack('>IIi', data[s[4]:s[4]+s[5]]):
            if not lo <= addr < hi:
                continue
            if info % 256 != 3 or addr%4 or addr+4 > hi or addr in result:
                raise ValueError('unexpected relocation')
            sym = sections[s[6]]
            off = struct.unpack_from('>I', data, sym[4]+(info >> 8)*16)[0]
            result[addr] = text(sections[sym[6]][4]+off), add
    return lo, hi, result


def scan(lines, lo, hi, writes):
    # GNU ld wraps long section names. Collect live contributions only.
    label = ''
    previous = lo
    assigned = {}
    sections = {}
    for line in lines:
        if line.startswith(' .'):
            label = line.split()[0]
            line = line[1+len(label):]
        parts = line.split()
        if len(parts) != 3 or not parts[0].startswith('0x') or not parts[1].startswith('0x'):
            continue
        a, size = int(parts[0], 16), int(parts[1], 16)
        if size == 0 or not lo <= a < hi:
            continue
        if (a < previous or a+size > hi or not label.startswith('.data.rel.ro')):
            raise ValueError((hex(a), size, label, parts[2]))
        previous = a+size
        tag = (parts[2], label)
        if tag in sections:
            raise ValueError(('ambiguous', tag))
        sections[tag] = (a, size)
        for addr in range((a+3)&~3, a+size, 4):
            if addr in writes:
                assigned[addr] = (tag, addr-a, writes[addr])
        label = ''
    if assigned.keys() != writes.keys() or previous != hi:
        raise ValueError(('incomplete map', len(assigned), len(writes), previous, hi))
    return sections, assigned


def contributions(path, lo, hi):
    found = False
    with path.open() as stream:
        for line in stream:
            if not found:
                if not line.startswith('.data.rel.ro '):
                    continue
                fields = line.split()
                if int(fields[1], 16) != lo or int(fields[2], 16) != hi-lo:
                    raise ValueError('map does not match executable')
                found = True
            elif line.startswith('.'):
                break
            else:
                yield line
    if not found:
        raise ValueError('missing data section')


def inputs(directory):
    lo, hi, writes = relocations(directory/'soffice.bin')
    sections, assigned = scan(contributions(directory/'exec.map', lo, hi), lo, hi, writes)
    return sections, assigned


def selector(tag):
    # ld prints archive(member) in a map, but takes archive:member in scripts.
    path, section = tag
    return re.sub(r'\(([^)]+)\)$', r':\1', path)+'('+section+')'


def arrange(control, output):
    _, assigned = inputs(control)
    wanted = {selector(tag) for tag, _, _ in assigned.values()}
    head, rest = (control/'order.ld').read_text().split('.data.rel.ro : {\n')
    fields, tail = rest.split('\n}', 1)
    rows = fields.splitlines()
    seen = [row.strip() for row in rows if row.strip() in wanted]
    if not seen or len(seen) != len(wanted) or set(seen) != wanted:
        raise ValueError('missing or duplicate relocation targets in script')
    # Preserve the profile order inside both groups. Never change the input
    # list or introduce wildcards that could extract additional archive code.
    rows.sort(key=lambda row: row.strip() not in wanted)
    with output.open('x') as out:
        out.write(head+'.data.rel.ro : {\n'+'\n'.join(rows)+'\n}'+tail)
    print(len(wanted), 'input sections with external writes')


def verify(control, trial):
    a, x = inputs(control)
    b, y = inputs(trial)
    # This generated input belongs to each output directory. Match its
    # bytes first, then account for its different absolute path in the map.
    path = control.resolve()/'bind.o'
    other = trial.resolve()/'bind.o'
    if path.read_bytes() != other.read_bytes():
        raise ValueError('generated constructor table changed')
    old_key, new_key = (str(path), '.data.rel.ro'), (str(other), '.data.rel.ro')
    if old_key in b or new_key in a or old_key not in a or new_key not in b:
        raise ValueError('unexpected constructor table location')
    b[old_key] = b.pop(new_key)
    if {k: n for k, (_, n) in a.items()} != {k: n for k, (_, n) in b.items()}:
        raise ValueError('input contribution sizes changed')
    # Relative offsets inside each input section are stable. Require the
    # identical symbol and addend at every one of those offsets.
    if sorted(x.values()) != sorted(y.values()):
        raise ValueError('external relocation contract changed')
    before, after = (len({p//4096 for p in table}) for table in (x, y))
    if after >= before:
        raise ValueError(('no reduction in written pages', before, after))
    print(len(a), 'contributions,', len(x), 'writes,', before, 'to', after, 'target pages')


if __name__ == '__main__':
    mode, before, after = sys.argv[1:]
    {'arrange': arrange, 'verify': verify}[mode](Path(before), Path(after))
