# SPDX-License-Identifier: MPL-2.0
"""Resolve private SPARC class and storage addresses in the closed SS2 package."""
from collections import Counter
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
classes = runpy.run_path(str(here/'shared-classes251.py'))
addr, stage, check = (classes[k] for k in ('addr', 'stage', 'check'))
resolve = runpy.run_path(str(here/'check-shared-classes251.py'))['resolve']
relative_count = 0x6ffffff9
runtime = 'libstdc++.so.6'
# Only these two libraries have isolated default UDK class records.
helpers = {classes['helper'], 'libuno_salhelpergcc3.so.3'}


def isolated_owners(tree, sdk):
    # Unlike a cross-image binding this needs no dependency on soffice.bin.
    # A module shared with a standalone utility can use its own load base
    # too. Never assume that the editor is present in that process.
    program = tree/'libreoffice/program'
    cohort = []
    counts = Counter()
    required = {'.rela.dyn','.rela.plt','.data.rel.ro','.data','.got','.ctors'}
    for path in sorted(program.glob('*.so*')):
        if not path.is_file() or path.name == 'libuno_sal.so.3':
            continue
        image = stage['Elf'](path.read_bytes())
        if not required <= image.sec.keys():
            continue
        if not any(image.sy[i][3] in (17,33,18,34) and image.sy[i][-1]
                   and image.names[i].startswith(b'_Z') for i in image.now):
            continue
        cohort.append(path.name)
        counts.update(image.names)
    # Count all spellings in the candidate libraries, including undefined
    # references. Any second occurrence excludes that object everywhere.
    # All other providers, both SAL copies, standalone tools, the editor
    # and the transitive SDK closure remain exclusions.
    outside = addr['scope'](tree, sdk, compared=cohort, include_refs=True)
    _, utilities = classes['services']['utilities'](tree, program, include_refs=True)
    outside.update(utilities)
    outside.update(addr['Executable']((program/stage['main']).read_bytes()).names)
    outside.update(classes['tables'])
    return program, cohort, {key for key, n in counts.items()
                             if key and n == 1 and key not in outside}


def direct_owner(rows, needed):
    # Every occurrence is significant. A second definition, duplicate
    # record, version, weak import or indirect dependency disqualifies it.
    definitions = [(lib, info) for lib, (_, _, _, info, _, section), _ in rows if section]
    if len(definitions) != 1 or len({lib for lib, _, _ in rows}) != len(rows):
        return None
    owner, binding = definitions[0]
    if len(rows) < 2 or binding not in (17, 18, 33, 34):
        return None
    for lib, row, version in rows:
        if version != 1 or row[4]:
            return None
        if lib != owner and (row[1:] != (0, 0, 16 + (binding & 15), 0, 0)
                             or owner not in needed[lib]):
            return None
    return owner


def dependent_names(tree, sdk, program, cohort):
    # Only the defining DSO's own relocations may change. A dependent's
    # import is evidence of use, never a destination for a fixed address.
    tools, excluded = classes['services']['utilities'](tree, program, include_refs=True)
    paths = {f.name:f for f in program.glob('*.so*') if f.is_file() and not f.is_symlink()
             and f.name not in tools and f.name not in helpers and f.name != 'libuno_sal.so.3'}
    excluded.update(addr['scope'](tree, sdk, compared=paths, include_refs=True))
    excluded.update(stage['Executable']((program/stage['main']).read_bytes()).names)
    excluded.update(classes['tables'])
    candidates = set()
    for name in set(cohort).intersection(paths):
        image = stage['Elf'](paths[name].read_bytes())
        for i in image.now:
            key = image.names[i]
            if (image.sy[i][-1] and key not in excluded and not addr['sequence_type'](key)
                    and key.startswith((b'_ZTI', b'_ZTV', b'_ZTT', b'_ZN', b'_ZTh', b'_ZTv'))):
                candidates.add(key)
    references = {}
    needed = {}
    for name, path in paths.items():
        image = stage['Elf'](path.read_bytes())
        relevant = candidates.intersection(image.names)
        if not relevant:
            continue
        linked = classes['services']['image'](path)
        needed[name] = linked.needed
        for i, key in enumerate(image.names):
            if key in relevant:
                if i < image.ds[7] or (image.sy[i][-1] and linked.soname != name):
                    excluded.add(key)
                references.setdefault(key, []).append((name, image.sy[i], stage['version'](image, i)))
    selected = set()
    clients = set()
    for key, rows in references.items():
        if key not in excluded and direct_owner(rows, needed) is not None:
            selected.add(key)
            clients.update(lib for lib, row, _ in rows if not row[-1])
    for lib in sorted(clients):
        check(classes['mandatory'](stage['Elf'](paths[lib].read_bytes())) == needed[lib],
              ('inconsistent direct dependencies',lib))
    return selected


def owners(tree, sdk):
    program, cohort, private = isolated_owners(tree, sdk)
    return program, cohort, private | dependent_names(tree, sdk, program, cohort)


def storage(image, private):
    # A globally visible name can still have exactly one user and
    # definition in this closed package. Do not bind runtime helpers,
    # UNO sequence slots, RTTI or non-C++ data by this rule.
    _, _, chains = stage['index']['index'](image)
    sections = list(image.sec)
    owned = private.intersection(image.names)
    headers = addr['loads'](image)
    for chain in chains.values():
        for i in chain:
            key = image.names[i]
            if (key not in owned or not key.startswith((b'_ZN', b'_ZZ', b'_ZGVZ', b'_ZTT'))
                    or addr['sequence_type'](key)):
                continue
            # Keep local statics and their initialization guards in the
            # same ownership domain. The loader still writes only the GOT.
            if key.startswith(b'_ZGVZ') and b'_Z' + key[4:] not in owned:
                continue
            if key.startswith(b'_ZZ') and b'_ZGV' + key[2:] not in owned:
                continue
            _, value, size, info, other, idx = image.sy[i]
            if (not value or not size or info not in (17, 33) or other
                    or not 0 < idx < len(sections) or stage['version'](image, i) != 1):
                continue
            name = sections[idx]
            # A VTT is an array of construction vtable addresses. Bind
            # only its base in the GOT, never the array entries themselves.
            if key.startswith(b'_ZTT') and (info != 33 or name != '.data.rel.ro'
                                             or value % 4 or size % 4):
                continue
            if name not in ('.bss', '.data', '.rodata', '.data.rel.ro'):
                continue
            section = image.sec[name]
            zero = name == '.bss'
            offset = section[4] + value - section[3]
            flags = 4 if name == '.rodata' else 6
            check(section[1] == (8 if zero else 1) and section[2] == (2 if flags == 4 else 3)
                  and section[3] <= value and value + size <= section[3] + section[5]
                  and any(t == 1 and bits & flags == flags and va <= value
                          and value + size <= va + mem
                          and (value >= va + length if zero else
                               offset - pos == value - va and offset + size <= pos + length)
                          for t, pos, va, _, length, mem, bits, _ in headers),
                  ('unmapped module storage', key))
            yield key, (value, 1)


def methods(image, private, *, local_udk=False):
    # Only pointers to functions defined in this DSO's executable text.
    # A PLT entry can affect pointer identity. Exclude even unused stubs,
    # special symbol types, other ABI versions and non-method hooks.
    text = image.sec.get('.text')
    if not text:
        return
    headers = addr['loads'](image)
    for i in image.now - image.plt:
        key = image.names[i]
        _, value, size, info, other, section = image.sy[i]
        if (key not in private or not key.startswith((b'_ZN', b'_ZTh', b'_ZTv'))
                or info not in (18,34) or other or not size or not value or value%4
                or (local_udk and info != 18)
                or stage['version'](image,i) != (2 if local_udk else 1) or section!=list(image.sec).index('.text')):
            continue
        offset = text[4]+value-text[3]
        check(text[1:3]==(1,6) and text[3]<=value and value+size<=text[3]+text[5]
              and any(t==1 and flags==5 and pos<=offset and offset+size<=pos+length
                      and value-va==offset-pos for t,pos,va,_,length,_,flags,_ in headers),
              ('unmapped local method',key))
        yield key,(value,2)


def runtime_clients(program, desktop):
    # Relocations left for a DSO search after looking in the executable.
    # Use only imports. The local binding pass changes definitions and can
    # permute indices, but preserves the imported spellings in each section.
    defined = {key for key,s in zip(desktop.names,desktop.sy) if s[-1]}
    requests = classes['bound']['reuse']['requests']
    streams = {}
    for name in (*stage['apps'], 'libuno_cppuhelpergcc3.so.3', 'libconfigmgrlo.so',
                 'libvclplug_genlo.so', 'libuno_sal.so.3', 'libucpfile1.so', 'libpackage2.so'):
        directory = program.parents[1]/'pipewake' if name=='libuno_sal.so.3' else program
        image = stage['Elf']((directory/name).read_bytes())
        for sec in ('.rela.dyn', '.rela.plt'):
            streams[name,sec] = [image.names[i] for i in requests(image,sec)
                                 if not image.sy[i][-1] and image.names[i] not in defined]
    return streams


def runtime_prefix(image, desktop, clients):
    # Keep the desktop and runtime probes at exactly their previous
    # offsets, including failed probes. Within the remaining names group
    # editor and provider probes ahead of names without these callers.
    lookup = classes['bound']['lookup']
    own = image.now | image.plt
    fixed = own.union(lookup['walk'](image, [obj.names[i] for obj in (image,desktop)
                                            for i in obj.now | obj.plt]))
    used = set(lookup['walk'](image, {key for stream in clients.values() for key in stream}))
    weights = {i: len(image.t)*(2 if i in fixed else int(i in used))-s[0]
               for i,s in enumerate(image.sy)}
    packed = image.pack(weights)
    check(all(packed.sy[i]==image.sy[i] for i in fixed), 'runtime lookup prefix shifted')
    return packed, fixed


def runtime_tail(image, desktop, clients):
    packed, fixed = runtime_prefix(image, desktop, clients)
    # Preserve the fixed prefix. Group the remaining names by how many
    # caller sections visit them, then by the set of those callers. Try
    # each section as the leading tie breaker to account for page edges.
    walk = classes['bound']['lookup']['walk']
    streams = [set(walk(packed, stream)) for stream in clients.values()]
    width = len(streams)
    masks = [0]*len(packed.sy)
    for bit, ids in enumerate(streams):
        for i in ids:
            masks[i] |= 1 << bit

    def footprint(obj):
        counts = []
        for ids in streams:
            for size,shift in ((4096,0),(8192,0),(8192,4096)):
                pages = set()
                for i in ids:
                    start = obj.ss[4]+obj.sy[i][0]+shift
                    pages.update(range(start//size, (start+len(obj.names[i]))//size+1))
                counts.append(len(pages))
        return counts

    limit = footprint(packed)
    best = None
    for rotation in range(width):
        weights = {}
        for i, mask in enumerate(masks):
            rotated = (mask >> rotation) | ((mask & ((1 << rotation)-1)) << (width-rotation))
            users = width+1 if i in fixed else mask.bit_count()
            rank = (users << width) + (0 if i in fixed else rotated)
            weights[i] = rank*len(packed.t)-packed.sy[i][0]
        trial = packed.pack(weights)
        check(all(trial.sy[i]==packed.sy[i] for i in fixed), 'runtime request moved')
        costs = footprint(trial)
        if any(a>b for a,b in zip(costs,limit,strict=True)):
            continue
        totals = tuple(sum(costs[j::3]) for j in range(3))
        if any(n>=sum(limit[j::3]) for j,n in enumerate(totals)):
            continue
        score = (sum(totals),totals)
        if best is None or score < best[0]:
            best = score,trial
    check(best is not None, 'review runtime name groups against current imports')
    return best[1]


def runtime_names(image, desktop):
    # libstdc++ is shared by the tools and cannot assume a fixed desktop
    # address. Keep its entire PLT pending and include executable probes.
    bound = classes['bound']
    requests = bound['reuse']['requests']
    eager = requests(image,'.rela.dyn')
    pending = list(dict.fromkeys(eager + requests(image,'.rela.plt')))
    return bound['place'](image,{'eager':eager,'pending':pending},desktop)


def eligible(image, private, name):
    # No fixed desktop, tool or other provider address enters these DSOs.
    # A helper symbol must have exactly one occurrence in the full scope.
    # dependent_names excludes both helpers through the standalone tools.
    local_udk = name in helpers
    exported, blocked = classes['inventory'](
        image, provider=name if local_udk else None, local_udk=local_udk)
    # Inventory also validates UNO sequence type slots as aligned,
    # one-word zero-fill. Bind the address only, leaving lazy setup intact.
    targets = {key:(value, 1) for key, (value, _) in exported.items()
               if key in private and key not in blocked}
    if not local_udk:
        targets.update(storage(image, private))
    targets.update(methods(image, private, local_udk=local_udk))
    # Convert only whole symbolic runs, including the GOT and all
    # secondary address points of the same private vtable.
    slots = {v:(value, key) for v, _, value, key in
             addr['slots'](image, targets, module_objects=True, local_udk=local_udk)}
    prefix, runs = stage['rel']['groups'](image)
    changes = {}
    for index, run in runs.items():
        if all(v in slots for v, _ in run):
            changes.update((v, slots[v]) for v, _ in run)
    return prefix, changes


def records(image):
    return list(struct.iter_unpack('>III', image.bytes('.rela.dyn')))


def verify(before, after, private, name):
    # Check every byte apart from the RELA records and their prefix count.
    tags = addr['layout'](before)
    newtags = addr['layout'](after)
    prefix, changes = eligible(before, private, name)
    count, pos = tags[relative_count]
    check(changes and count == prefix and newtags[relative_count] ==
          (prefix + len(changes), pos), 'local class count')
    a, size = before.sec['.rela.dyn'][4:6]
    restored = bytearray(after.b)
    restored[a:a+size] = before.bytes('.rela.dyn')
    struct.pack_into('>I', restored, pos, count)
    check(restored == before.b, 'changed outside local class relocations')
    old, new = records(before), records(after)
    check(new[:prefix] == old[:prefix] and
          new[prefix+len(changes):] == [r for r in old[prefix:] if r[0] not in changes],
          'unrelated loader record moved')
    # Resolve by walking the original SysV chain independently of the plan.
    # All selected destinations are zero-seeded, writable, aligned words.
    expected = {}
    for v, info, addend in old[prefix:]:
        if v not in changes:
            continue
        key = before.names[info >> 8]
        kind = info & 255
        check(kind in (3, 20) and key in private, 'nonlocal class reference')
        method = before.sy[info>>8][3] in (18,34)
        base = resolve(before, key, local_object=not method, local_method=method,
                       local_udk=name in helpers)
        if method:
            check(kind==3 and not addend and info>>8 not in before.plt,
                  'nonlocal method address')
        elif addend:
            size = before.sy[info >> 8][2]
            check(kind == 3 and key.startswith(b'_ZTV') and
                  8 <= addend <= size - 4 and addend % 4 == 0,
                  'invalid private vtable displacement')
        elif kind == 3:
            check(key.startswith((b'_ZTV', b'_ZTI', b'_ZTS')), 'non-GOT private storage')
        expected[v] = base + addend
    actual = new[prefix:prefix+len(changes)]
    check(all(info == 22 for _, info, _ in actual)
          and {v:d for v, _, d in actual} == expected
          and len(expected) == len(actual), 'incorrect base-relative class address')
    check(after.now < before.now and before.imports(before.now) == after.imports(after.now),
          'unexpected change to external imports')
    return len(actual), len(before.now - after.now)


def prepare(tree, sdk):
    program, cohort, private = owners(tree, sdk)
    _, funcs = classes['calls']['inventory'](program)
    desktop = stage['Executable']((program/stage['main']).read_bytes())
    verify_layout = runpy.run_path(str(here/'check-bound-layout251.py'))['verify']
    clients = runtime_clients(program,desktop)
    totals = Counter()
    for name in cohort:
        image = stage['rel']['read_image'](program, name)
        tags = addr['layout'](image)
        prefix, changes = eligible(image, private, name)
        if not changes:
            continue
        rows = records(image)
        # The existing prefix and relative run initializer remain intact.
        # R_SPARC_RELATIVE uses the loaded base plus the link-time address.
        converted = [(v, 22, changes[v][0]) for v, _, _ in rows if v in changes]
        remaining = [r for r in rows[prefix:] if r[0] not in changes]
        check(remaining, 'empty symbolic suffix')
        data = bytearray(image.b)
        off = image.sec['.rela.dyn'][4] + prefix*12
        for v, info, addend in converted + remaining:
            struct.pack_into('>III', data, off, v, info, addend)
            off += 12
        struct.pack_into('>I', data, tags[relative_count][1], prefix+len(converted))
        result = bytes(data)
        converted_image = stage['Elf'](result)
        slots, names = verify(image, converted_image, private, name)
        if name in stage['apps'] or name==runtime:
            # Only the final relocation stream determines which names the
            # loader reads. Keep the desktop and other providers untouched.
            placed = (runtime_names(converted_image,desktop) if name==runtime else
                      classes['editor_names'](converted_image,desktop,funcs))
            if name==runtime:
                placed = runtime_tail(placed,desktop,clients)
            verify_layout(converted_image, placed)
            result = placed.b
        totals.update(files=1, slots=slots, names=names)
        print(name, 'module-relative slots', slots, 'fewer eager names', names)
        yield name, result
    check(totals['names'], 'no local class bindings')
    print('local class totals', dict(totals))
