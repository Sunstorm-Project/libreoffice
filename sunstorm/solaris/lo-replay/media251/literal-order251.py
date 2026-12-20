"""Gather shared string literals and RTTI names by their surviving linker owner."""
import collections
from pathlib import Path
import re
import argparse


def paths(name):
    if name == "libsofficeapp.so":
        return "core.map", "order.ld", name, "selected"
    return name+".layout", name+".ld", name+".stripped", name+".selected"


def scan(folder, files):
    counts = collections.Counter()
    found = {}
    active = False
    pending = None
    with (folder/files[0]).open(errors='replace') as stream:
        for line in stream:
            if line.startswith('.rodata '):
                active = True
            elif active and line.startswith('.'):
                break
            if line.startswith((' .rodata._ZTAXtlN3rtl', ' .rodata._ZTS')):
                pending = line.split()[0]
                counts[pending] += 1
                if len(line.split()) == 1:
                    continue
                line = line[len(pending)+1:]
            if pending and active:
                m = re.fullmatch(r'\s*0x([a-f0-9]+)\s+0x([a-f0-9]+)\s+(\S+)\s*', line)
                if not m:
                    raise ValueError(line)
                address, size, owner = m.groups()
                if int(size,16) and re.fullmatch(r'/[\w./+-]+\.o', owner):
                    if pending in found:
                        raise ValueError('multiple owners '+pending)
                    found[pending] = int(address,16), int(size,16), owner
            pending = None
    if not found:
        raise ValueError('no literals')
    return counts, found


def pages(items):
    return {p for start,size,_ in items for p in range(start//4096,(start+size+4095)//4096)}


def plan(base, out, profile, files):
    counts, found = scan(base, files)
    heat = dict(tuple(map(int, line.split())) for line in profile.read_text().splitlines())
    src = (base/files[1]).read_text()
    prefix, tail = src.split('.rodata : {')
    existing = set(re.findall(r'\((\.rodata\.[^()]+)\)', tail))
    def hot(name):
        return max(heat.get(p,0) for p in pages([found[name]]))
    chosen = [name for name in found if name not in existing and counts[name]>=3 and hot(name)>=4096*16]
    chosen.sort(key=lambda n: (-counts[n],-hot(n),found[n][0]))
    addresses = [found[n] for n in chosen]
    if not chosen or not tail.endswith('}\n'):
        raise ValueError('check trace and script')
    print(len(found), len(existing), len(chosen), sum(s for _,s,_ in addresses), len(pages(addresses)))
    lines = ''.join(f'  {found[n][2]}({n})\n' for n in chosen)
    (out/files[1]).write_text(prefix+'.rodata : {'+tail[:-2]+lines+'}\n')
    (out/files[3]).write_text('\n'.join(chosen)+'\n')


def verify(base, out, files):
    import struct
    old, new = (scan(p, files)[1] for p in (base, out))
    if old.keys() != new.keys():
        raise ValueError('literal set changed')
    def contents(folder, entries):
        data = (folder/files[2]).read_bytes()
        if data[:6] != b'\x7fELF\x01\x02':
            raise ValueError('expected big-endian ELF32')
        shoff, = struct.unpack_from('>I',data,32)
        size,count,idx = struct.unpack_from('>HHH',data,46)
        if size != 40:
            raise ValueError('unexpected section header')
        sections = [struct.unpack_from('>10I',data,shoff+i*size) for i in range(count)]
        names = sections[idx][4]
        section, = [s for s in sections if data.startswith(b'.rodata\0', names+s[0])]
        start,off,length = section[3:6]
        if start != off or off+length > len(data):
            raise ValueError('unexpected read-only data layout')
        for key,(pos,n,owner) in entries.items():
            if not start <= pos < pos+n <= start+length:
                raise ValueError(key)
            yield key,(owner,data[pos:pos+n])
    a,b = dict(contents(base,old)),dict(contents(out,new))
    for k in a:
        if a[k]!=b[k]:
            raise ValueError('changed literal '+k)
    selected = (out/files[3]).read_text().splitlines()
    if len(selected) != len(set(selected)) or not set(selected) <= old.keys():
        raise ValueError('invalid selection')
    if selected != sorted(selected, key=lambda key: new[key][0]):
        raise ValueError('linked order differs from plan')
    before,after = [len(pages(t[k] for k in selected)) for t in (old,new)]
    if after>=before:
        raise ValueError('no improvement')
    print(len(a),'verified;',len(selected),'selected;',before,'to',after,'pages')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--image', default='libsofficeapp.so',
                        choices=['libsofficeapp.so','libswlo.so','libsclo.so','libsdlo.so'])
    parser.add_argument('base', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('profile', type=Path, nargs='?')
    args = parser.parse_args()
    if args.verify == (args.profile is not None):
        parser.error('provide a profile only when generating the plan')
    if args.base.resolve() == args.out.resolve():
        parser.error('use separate directories for control and candidate')
    if args.verify:
        verify(args.base, args.out, paths(args.image))
    else:
        plan(args.base, args.out, args.profile, paths(args.image))
