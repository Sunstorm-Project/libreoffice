"""Split a pinned SPARC Draw object list into the desktop and two filter DSOs."""
from pathlib import Path
import os
import re
import struct
import subprocess as sp
import sys

shape = '_ZN15SvxMSDffManager11ReadObjTextER8SvStreamP9SdrObject'
constructor = 'css_comp_Impress_oox_PowerPointExport'
prefixes = {'_Z9ImportPPT': 'sst_ppt_import_v1', '_Z9ExportPPT': 'sst_ppt_export_v1',
            '_Z7SaveVBA': 'sst_ppt_preserve_v1', constructor: 'sst_pptx_export_v1'}
names = ('libsdlo.so', 'libsstpptin.so', 'libsstpptout.so')


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def symbols(data):
    # Only change visibility in fresh copies of ELF32 MSB SPARC relocatables.
    require(data[:6] == b'\x7fELF\x01\x02' and struct.unpack_from('>HH', data, 16) == (1, 2),
            'Expected SPARC object')
    offset, = struct.unpack_from('>I', data, 32)
    width, count = struct.unpack_from('>HH', data, 46)
    require(width == 40 and count, 'Invalid section headers')
    sections = list(struct.iter_unpack('>10I', data[offset:offset+width*count]))
    table, = [s for s in sections if s[1] == 2]
    strings = sections[table[6]]
    require(table[9] == 16 and strings[1] == 3, 'Invalid symbol table')
    text = data[strings[4]:strings[4]+strings[5]]
    for pos in range(table[4], table[4]+table[5], 16):
        index, _, _, info, other, section = struct.unpack_from('>IIIBBH', data, pos)
        if index and (info >> 4) in (1, 2, 10):
            yield text[index:text.index(0, index)].decode('ascii'), section != 0, other, pos+13


def group(path):
    return 1 if '/filter/ppt/' in path else 2 if '/filter/eppt/' in path else 0


def partition(out, base, version):
    inputs = (base/'libsdlo.so.list').read_text().split()
    require(len(inputs) == len(set(inputs)), 'Duplicate Draw objects')
    defs, refs = ([set() for _ in names] for _ in range(2))
    for path in inputs:
        i = group(path)
        for sym, defined, _, _ in symbols(Path(path).read_bytes()):
            (defs if defined else refs)[i].add(sym)
    mapping = {}
    wrapper = {n for n, defined, _, _ in symbols((out/'dispatch.o').read_bytes()) if defined}
    for prefix, entry in prefixes.items():
        sym, = [s for s in defs[1] | defs[2] if s.startswith(prefix)]
        require(sym in wrapper, 'Draw dispatch ABI changed: '+sym)
        mapping[sym] = entry
    require((refs[0]-defs[0]) & (defs[1] | defs[2]) == set(mapping)-{constructor},
            'Review new direct filter calls')
    require(shape in refs[0], 'Review legacy text import')
    shared = set()
    for i in (1, 2):
        shared.update((refs[i]-defs[i]) & defs[0])
        require(not ((refs[i]-defs[i]) & (defs[3-i]-defs[0])), 'Cross-filter references')
    require(shared and all(re.fullmatch(r'_Z\w+', s) for s in shared), 'Unexpected Draw API')
    (out/'shared').write_text('\n'.join(sorted(shared))+'\n')
    # Make only the needed Draw members visible to the filter modules.
    script = version.read_text()
    require(script.startswith('{ local:') and script.count(':') == 1, 'Unexpected private map')
    # An upstream map may put multiple local names on one line.
    script = re.sub(r'(?<!\S)(_Z\w+);', lambda m: '' if m[1] in shared else m[0], script)
    (out/'draw.map').write_text(script)
    order = (base/'libsdlo.so.order').read_text()
    lists = [[str(out/'dispatch.o')], [], []]
    for index, path in enumerate(inputs):
        i = group(path)
        data = bytearray(Path(path).read_bytes())
        edits = {}
        changed = False
        for sym, defined, other, pos in symbols(data):
            if sym in shared and (other & 3) in (1, 2):
                data[pos] &= 0xfc
                changed = True
            if i and sym in mapping:
                edits[sym] = mapping[sym]
            if not i and sym == shape and not defined:
                edits[sym] = 'sst_read_shape_v1'
        if changed or edits:
            target = out/(str(index)+'-'+Path(path).name)
            target.write_bytes(data)
            if edits:
                sp.run(['sparc-sun-solaris2.7-objcopy',
                        *['--redefine-sym='+a+'='+b for a,b in edits.items()], target], check=True)
            order = order.replace(path+'(', str(target)+'(')
            path = str(target)
        lists[i].append(path)
    (out/'draw.order').write_text(order)
    for name, items in zip(names, lists):
        (out/(name+'.list')).write_text(' '.join(items)+'\n')
    print('Draw API', len(shared), 'objects', list(map(len, lists)), flush=True)


def build(out, base, version, runs):
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as d
    partition(out, base, version)
    old = sp.check_output(['readelf', '-d', d.old/names[0]], text=True)
    skip = {'libgcc_s.so.1','libstdc++.so.6','libsolcompat.so.1','libxmlsecurity.so',
            'libicglo.so','libtextconversiondlgslo.so'}
    filters = {'libmsfilterlo.so','libooxlo.so'}
    needed = re.findall(r'\(NEEDED\).*?\[(.*?)\]', old)
    require(filters <= set(needed), 'Review original Draw dependencies')
    for i, name in enumerate(names):
        libs = [d.o/n for n in needed if n not in skip and (i or n not in filters) and (d.o/n).is_file()]
        if i:
            libs.insert(0, out/names[0])
            entries = [v for v in prefixes.values() if ('import' in v) == (i == 1)]
            script = out/(name+'.map')
            script.write_text('{ global: '+'; '.join(entries)+'; local: *; };\n')
            start = d.start
        else:
            script = out/'draw.map'
            require(Path(d.start[0]).name == 'crti.o', 'Unexpected initializer order')
            start = [d.start[0], runs, *d.start[1:], d.root/'preview-demand/hint.o', '-Wl,--section-ordering-file='+str(out/'draw.order')]
        sp.run([*d.flags, '-shared', '-Wl,-Bsymbolic-functions,-soname,'+name,
                '-Wl,--gc-sections,--version-script='+str(script), *start,
                '@'+str(out/(name+'.list')), *libs, '-Wl,--start-group', *d.archives,
                '-Wl,--end-group', *d.deps, *d.end, '-o', out/name], check=True)
        sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', out/name], check=True)
        print(name, (out/name).stat().st_size, flush=True)


if __name__ == '__main__':
    build(*(Path(x).resolve() for x in sys.argv[1:]))
