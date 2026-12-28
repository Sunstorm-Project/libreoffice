# SPDX-License-Identifier: MPL-2.0
"""Audit a matched GCC class RTTI link before processing the desktop."""
from collections import Counter
from pathlib import Path
import runpy
import struct

stage = runpy.run_path(str(Path(__file__).with_name('resident-stage251.py')))
check, Image, Executable, Elf = (stage[k] for k in ('check','Image','Executable','Elf'))
base = b'N10__cxxabiv117__class_type_infoE'
single = b'N10__cxxabiv120__si_class_type_infoE'
multiple = b'N10__cxxabiv121__vmi_class_type_infoE'
root = b'St9type_info'
classes = (base, single, multiple, root)
objects = {b'_ZT'+kind+c for kind in (b'I',b'S',b'V') for c in classes}
tables = {b'_ZTV'+c for c in classes if c != root}


def anchors(e):
    found = {}
    for i, name in enumerate(e.names):
        if name not in objects:
            continue
        _, addr, size, info, visibility, index = e.sy[i]
        sec = '.rodata' if name.startswith(b'_ZTS') else '.data.rel.ro'
        start, off, length = e.sec[sec][3:6]
        check(name not in found and info == 33 and not visibility and
              index == list(e.sec).index(sec) and stage['version'](e,i) == 1 and
              start <= addr < addr+size <= start+length, ('class ABI', name))
        found[name] = addr, e.b[off+addr-start:off+addr-start+size]
    check(found.keys() == objects, 'missing class ABI object')
    return found


def verify_tables(exe, runtime):
    fixed, shared = anchors(exe), anchors(runtime)
    check(all(len(fixed[k][1]) == len(shared[k][1]) for k in objects), 'class ABI size')
    text, _, size = exe.sec['.text'][3:6]
    for c in classes:
        string, name = fixed[b'_ZTS'+c]
        dest, data = fixed[b'_ZTI'+c]
        vptr = fixed[b'_ZTV'+(base if c == root else single)][0]+8
        expected = struct.pack('>II', vptr, string)
        if c != root:
            expected += struct.pack('>I',fixed[b'_ZTI'+(root if c == base else base)][0])
        check(data == expected and name == shared[b'_ZTS'+c][1] == c+b'\0',
              ('wrong type descriptor',c))
        table = fixed[b'_ZTV'+c][1]
        check(table[:8] == struct.pack('>II',0,dest) and len(table)>8 and
              all(v%4 == 0 and text <= v < text+size for v, in struct.iter_unpack('>I',table[8:])),
              ('wrong type dispatch',c))
    return fixed


def records(e,section):
    return Counter((e.names[i>>8], i&255, add) for _,i,add in
                   struct.iter_unpack('>III',e.bytes(section)))


def verify(program, prior, source):
    main, core = stage['main'], stage['core']
    before, after = (Image(p/main) for p in (prior,source))
    exports = {k.decode() for k in objects}
    imports = {k.decode() for k in tables}
    check(before.defs.isdisjoint(exports) and after.defs == before.defs | exports and
          imports <= before.refs and after.refs == before.refs-imports and
          after.weak_refs == before.weak_refs and after.needed == before.needed and
          (prior/core).read_bytes() == (source/core).read_bytes(), 'unrelated desktop ABI change')
    runtime = program/'libstdc++.so.6'
    for path in program.glob('*.so*'):
        if path.is_file() and not path.is_symlink() and path != runtime:
            check(exports.isdisjoint(Image(path).defs), ('additional class provider',path))
    a,b = (Executable((p/main).read_bytes()) for p in (prior,source))
    fixed = verify_tables(b, Elf(runtime.read_bytes()))
    old = records(a,'.rela.dyn')
    new = records(b,'.rela.dyn')
    removed = Counter({(k,3,8):old[k,3,8] for k in tables})
    check(min(removed.values())>0 and old-new == removed and
          new-old == Counter((k,20,0) for k in tables) and
          records(a,'.rela.plt') == records(b,'.rela.plt'), 'unexpected runtime relocations')
    # A local class can follow the ABI objects. Translate only across the
    # exact contiguous insertion verified by the exported symbol extents.
    start, old_off, size = a.sec['.data.rel.ro'][3:6]
    target, off, length = b.sec['.data.rel.ro'][3:6]
    ranges = sorted((v-target,v-target+len(data)) for k,(v,data) in fixed.items()
                    if not k.startswith(b'_ZTS'))
    first, end = ranges[0][0], ranges[-1][1]
    check(end-first == length-size and all(x[1]==y[0] for x,y in zip(ranges,ranges[1:])),
          'noncontiguous class descriptor insertion')

    def owner(exe, slot):
        addr, offset, extent = exe.sec['.rodata'][3:6]
        pos = exe.word(slot+4) - addr
        check(0 <= pos < extent, 'class name outside read-only data')
        begin = offset+pos
        stop = exe.b.find(b'\0',begin,offset+extent)
        check(stop > begin, 'invalid class name')
        return exe.b[begin:stop]

    writes = {v for v,_,_ in struct.iter_unpack('>III', b.bytes('.rela.dyn'))}
    seen = set()
    for v,info,add in struct.iter_unpack('>III',a.bytes('.rela.dyn')):
        key = a.names[info>>8]
        if key in tables:
            pos = v-start
            shifted = pos if pos < first else pos + end-first
            check(info&255 == 3 and add == 8 and 0 <= pos <= size-8 and
                  pos%4 == 0 and pos not in seen and target+shifted not in writes and
                  b.word(off+shifted) == fixed[key][0]+8 and
                  owner(a,old_off+pos) == owner(b,off+shifted),
                  ('bad class pointer',pos,key))
            seen.add(pos)
    check(len(seen) == sum(removed.values()), 'unverified class pointers')
    print(len(seen), 'fixed class pointers, executable non-PLT writes',
          sum(old.values()), '->', sum(new.values()))


if __name__ == '__main__':
    import sys
    control, trial = map(Path,sys.argv[1:])
    verify(trial, control, trial)
