# SPDX-License-Identifier: MPL-2.0
"""Bind the fixed SS2 desktop's C++ class objects in its private clients."""
from collections import Counter
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
services = runpy.run_path(str(here/'service-bindings251.py'))
audit, addr, calls, stage, main, check = (services[k] for k in
    ('audit', 'addr', 'calls', 'stage', 'main', 'check'))
bound = runpy.run_path(str(here/'bound-layout251.py'))
abi = addr['abi']
classes, tables = abi['objects'], abi['tables']


def ordinary(image):
    # Require the same executable-first SysV search used by the SS2 profile.
    # No SYMBOLIC, direct bindings, filters, alternate index or group flags.
    expected = {4:image.sec['.hash'][3], 5:image.ss[3], 6:image.ds[3],
                10:image.ss[5], 11:16}
    if '.gnu.version' in image.sec:
        expected[0x6ffffff0] = image.sec['.gnu.version'][3]
    matched = set()
    for tag, value in struct.iter_unpack('>II', image.bytes('.dynamic')):
        if not tag:
            break
        if tag in expected or tag == 0x6ffffff0:
            check(tag not in matched and expected.get(tag) == value, 'class lookup mapping')
            matched.add(tag)
        check(tag not in (16, 0x6ffffef5, 0x6ffffeff, 0x7ffffffd, 0x7fffffff)
              and not (tag in (30, 0x6ffffffb) and value), 'nonstandard lookup scope')
    check(matched == expected.keys(), 'incomplete class lookup mapping')


# The two RTL empty strings are separate immutable objects. Preserve
# executable-first identity, including when the bytes happen to match.
empty_strings = {b'_ZN3rtl7OString5emptyE', b'_ZN3rtl8OUString5emptyE'}


# gengal is another ET_EXEC, never a member of the desktop lookup scope.
# Keep scanning its dependencies, including standalone UNO providers.
tool_sequence = b'_ZN3com3sun4star3uno8SequenceINS2_3AnyEE7s_pTypeE'
helper = 'libuno_cppuhelpergcc3.so.3'
uno_info = (b'_ZTIN3com3sun4star', b'_ZTSN3com3sun4star')


udk_providers = {helper, 'libuno_cppu.so.3', 'libuno_salhelpergcc3.so.3'}
# The same compiler support types occur in all three UDK providers.
# Limit these exceptions to RTTI objects and their literal names.
support_rtti = {prefix+key for prefix in (b'_ZTI',b'_ZTS') for key in (
    b'St16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE1EE',
    b'St11_Mutex_baseILN9__gnu_cxx12_Lock_policyE1EE',
    b'N9__gnu_cxx7__mutexE', b'St19_Sp_make_shared_tag')}
# Later UDK copies of these implementation types never supply the
# executable address. Only accept the audited helper's versioned copies.
helper_rtti = {prefix+key for prefix in (b'_ZTI', b'_ZTS') for key in (
    b'N9__gnu_cxx24__concurrence_lock_errorE', b'N9__gnu_cxx26__concurrence_unlock_errorE',
    b'N4cppu14WeakImplHelperIJN3com3sun4star4lang14XEventListenerEEEE',
    b'N4cppu14WeakImplHelperIJN3com3sun4star5beans16XPropertySetInfoEEEE',
    b'N4cppu14WeakImplHelperIJN3com3sun4star9container12XEnumerationEEEE',
    b'N5boost9container9exceptionE', b'N5boost9container12length_errorE')}
tool_rtti = {prefix+key for prefix in (b'_ZTIN3com3sun4star3uno',b'_ZTSN3com3sun4star3uno')
             for key in (b'9ExceptionE',b'16RuntimeExceptionE',b'19DeploymentExceptionE')}


def udk_definition(image, provider):
    check(provider in udk_providers,'unknown UDK provider')
    # Validate the helper's default version in the actual dynamic tables.
    # Never use its versioned addresses in a different image.
    ordinary(image)
    tags = {}
    for tag, value in struct.iter_unpack('>II', image.bytes('.dynamic')):
        if not tag:
            break
        if tag in (14, 0x6ffffffc, 0x6ffffffd):
            check(tag not in tags, 'duplicate helper version tag')
            tags[tag] = value
    h = image.sec['.gnu.version_d']
    vs = image.sec['.gnu.version']
    check(h[1:3] == (0x6ffffffd,2) and h[6] == image.ds[6]
          and vs[1:3] == (0x6fffffff,2) and vs[5] == 2*len(image.sy)
          and tags.get(0x6ffffffc) == h[3] and tags.get(0x6ffffffd) == h[7]
          and vs[6] == list(image.sec).index('.dynsym') and 14 in tags
          and image.t[tags[14]:].startswith(provider.encode()+b'\0'), 'helper version layout')
    for section in (h,vs):
        check(any(t == 1 and flags&4 and pos <= section[4]
                  and section[4]+section[5] <= pos+length and section[4]-pos == section[3]-va
                  for t,pos,va,_,length,_,flags,_ in addr['loads'](image)), 'unmapped helper versions')
    data = image.bytes('.gnu.version_d')
    offset = 0
    found = set()
    for n in range(h[7]):
        version,flags,index,count,code,aux,step = struct.unpack_from('>HHHHIII',data,offset)
        end = offset+step if step else len(data)
        check(version == 1 and index not in found and count and aux >= 20
              and offset+aux+8 <= end <= len(data) and bool(step) == (n+1<h[7]),
              'invalid helper version definition')
        found.add(index)
        if index == 2:
            name,more = struct.unpack_from('>II',data,offset+aux)
            check(not flags and count == 1 and not more and code == stage['lookup']['bucket'](b'UDK_3_0_0',1<<32)
                  and image.t[name:].startswith(b'UDK_3_0_0\0'), 'unexpected helper ABI')
        offset = end
    check(2 in found,'missing UDK_3_0_0')


def inventory(image, *, strings=False, provider=None, local_udk=False):
    check(not local_udk or provider in udk_providers, 'unknown local UDK provider')
    if provider is not None:
        udk_definition(image,provider)
    else:
        ordinary(image)
    names = Counter(image.names)
    # Hash order remains unchanged. Verify membership and the bucket of
    # every retained symbol before using an executable-first resolution.
    _, _, chains = stage['index']['index'](image)
    exported = {i for chain in chains.values() for i in chain}
    headers = addr['loads'](image)
    sections = list(image.sec)
    eligible = {}
    blocked = set()
    for i, (_, value, size, info, other, idx) in enumerate(image.sy):
        name = image.names[i]
        sequence = addr['sequence_type'](name)
        empty = strings and name in empty_strings
        if not idx or not (empty or sequence or name.startswith((b'_ZTI', b'_ZTS', b'_ZTV'))):
            continue
        label = name.startswith(b'_ZTS')
        version = stage['version'](image,i)
        # Some split DSOs retain local RTTI in the dynamic hash table.
        # STB_LOCAL records before sh_info cannot supply another image.
        # Never put one in the eligible set or rewrite its own references.
        rtti = name.startswith(uno_info) or name in support_rtti
        if (rtti and image.image_type==3 and i<image.ds[7] and info==1
                and not other and version==1 and names[name]==1):
            continue
        # Later, compatible default UDK definitions are witnesses only.
        # Cross-image bindings still require unversioned endpoints.
        # The local pass accepts only this provider's own default UDK
        # records and separately requires package-wide isolation.
        duplicate = provider is not None and version==2 and (
            name in support_rtti or (provider==helper and (name.startswith(uno_info) or name in helper_rtti)))
        permitted = version == 2 if local_udk else version == 1 or duplicate
        section = '.bss' if sequence else '.rodata' if label or empty else '.data.rel.ro'
        if (name in classes or names[name] != 1 or i<image.ds[7] or i not in exported or other
                or info != 33 or not size or not value or not permitted
                or idx >= len(sections) or sections[idx] != section
                or (not label and (value%4 or size%4))):
            blocked.add(name)
            continue
        h = image.sec[section]
        if sequence:
            # Only fix the GOT address. The pointer itself must still start
            # in zero-fill and be initialized on demand by the UNO runtime.
            if (size != 4 or h[1:3] != (8,3) or not h[3] <= value <= h[3]+h[5]-4
                    or not any(t == 1 and flags&6 == 6 and va+length <= value <= va+mem-4
                               for t,_,va,_,length,mem,flags,_ in headers)):
                blocked.add(name)
            else:
                eligible[name] = (value, size)
            continue
        off = h[4]+value-h[3]
        check(h[1] == 1 and h[2]&2 and h[3] <= value and value+size <= h[3]+h[5]
              and any(t == 1 and flags&4 and pos <= off and off+size <= pos+length
                      and off-pos == value-va for t,pos,va,_,length,_,flags,_ in headers),
              ('unmapped class object',name))
        if empty:
            # 32-bit SPARC static reference flag, zero length, terminator
            # and padding. A different ABI or writable copy is ineligible.
            if (size != 12 or h[2] != 2 or image.b[off:off+size] != b'@'+bytes(11)
                    or not any(t == 1 and flags in (4,5) and pos <= off
                               and off+size <= pos+length and off-pos == value-va
                               for t,pos,va,_,length,_,flags,_ in headers)):
                blocked.add(name)
                continue
        if label and image.b[off:off+size] != name[4:]+b'\0':
            blocked.add(name)
            continue
        eligible[name] = (value, size)
    return eligible, blocked


def mandatory(image):
    ordinary(image)
    # Only the observed SPARC dependency, constructor, lookup, relocation
    # and version tags. Reject DT_POSFLAG_1 (including lazy loading),
    # filters, alternate scopes and unreviewed extensions.
    allowed = {*range(15), 20, 23, 0x6ffffff0, 0x6ffffff9, 0x6ffffffe, 0x6fffffff}
    dynamic = list(struct.iter_unpack('>II', image.bytes('.dynamic')))
    check(dynamic and dynamic[-1] == (0,0) and all(tag in allowed for tag,_ in dynamic),
          'conditional dependency')
    end = dynamic.index((0,0))
    check(all(tag for tag,_ in dynamic[:end]) and not any(tag or val for tag,val in dynamic[end:]),
          'invalid dependency terminator')
    return {image.t[v:image.t.index(0,v)].decode('ascii') for tag,v in dynamic if tag==1}


def dependents(program, roots, tools):
    # A load of a dependent already requires one of the service roots
    # with a surviving strong, eager import. Follow only ordinary NEEDED
    # edges. Never introduce an edge, or infer one from a UNO registration.
    remaining = {}
    for path in sorted(program.glob('lib*.so*')):
        if path.name in roots or path.name in tools or not path.is_file() or path.is_symlink():
            continue
        remaining[path.name] = services['image'](path).needed
    reached = set(roots)
    while True:
        added = {name for name, needs in remaining.items() if needs & reached}
        if not added:
            return reached - roots
        for name in sorted(added):
            image = stage['rel']['read_image'](program,name)
            check(mandatory(image) == remaining[name], ('dependency mismatch',name))
            del remaining[name]
        reached.update(added)


def clients(tree, sdk):
    program = tree/'libreoffice/program'
    modules, _ = calls['inventory'](program)
    # Same eligible services as the preceding pass. Each still has the
    # mandatory unresolved desktop import retained by service-bindings.
    dependencies = {name for name,*_ in services['plan'](tree,sdk)}
    tools, standalone = services['utilities'](tree,program,executable_only=empty_strings | tool_rtti | {tool_sequence})
    cohort = set(modules) | dependencies
    check(not cohort & tools and main not in cohort and not dependencies.intersection(modules),
          'shared class client set')
    cohort.update(dependents(program, dependencies, tools | set(modules)))
    return program, cohort, standalone


def select(tree, sdk):
    program, cohort, excluded = clients(tree,sdk)
    exe = addr['Executable']((program/main).read_bytes())
    desktop, blocked = inventory(exe, strings=True)
    check(tables.isdisjoint(excluded), 'standalone class provider')
    runtime = None
    excluded.update(blocked)
    shared = set()
    compared = set()
    # Check definitions in optional providers too, but never modify them
    # unless they independently require the desktop. Always exclude SAL
    # (the program and pipewake variants), standalone tools and SDK exports.
    for path in sorted(program.glob('*.so*')):
        if not path.is_file() or path.name == 'libuno_sal.so.3':
            continue
        exports = {key.encode('ascii') for key in services['image'](path).defs}
        runtime_file = path.name == 'libstdc++.so.6'
        if not runtime_file:
            check(tables.isdisjoint(exports), ('additional class provider',path))
            if path.name not in cohort and not desktop.keys() & exports:
                continue
        image = stage['Elf'](path.read_bytes())
        if runtime_file:
            runtime = image
        provider = path.name if path.name in udk_providers else None
        entries, blocked = inventory(image, strings=True, provider=provider)
        check(desktop.keys() & exports <= entries.keys() | blocked,
              ('missing class definition', path.name))
        compared.add(path.name)
        excluded.update(blocked)
        for key in desktop.keys() & entries.keys():
            if desktop[key][1] == entries[key][1]:
                if path.name in cohort:
                    shared.add(key)
            else:
                excluded.add(key)
    # Reject strong, hidden, mismatched and unrecognized versioned definitions.
    check(cohort <= compared and udk_providers <= compared-cohort, 'review class client or UDK providers')
    external = addr['scope'](tree,sdk,compared=compared)
    excluded.update(external)
    targets = {key:(desktop[key][0],1) for key in shared-excluded}
    check(targets, 'no compatible desktop classes')

    # These are the same fixed dispatch tables used by the desktop's own
    # RTTI. Require an executable-first lookup and a matching GCC runtime.
    check(runtime and tables.isdisjoint(external), 'ambiguous class runtime')
    fixed = abi['verify_tables'](exe,runtime)
    _, _, chains = stage['index']['index'](exe)
    visible = {exe.names[i] for chain in chains.values() for i in chain if i >= exe.ds[7]}
    check(tables <= visible, 'unreachable desktop class table')
    for key in tables:
        base, data = fixed[key]
        check(not base%4 and base+len(data) <= 1<<32, 'invalid class table address')
        targets[key] = (base,1)
    excluded.difference_update(tables)
    return program, cohort, exe, excluded, targets


def editor_names(image, desktop, funcs):
    # Repeat the binding layout after removing the last class lookups.
    # Keep the surviving loader records and their strings together.
    return bound['place'](image, bound['streams'](image,funcs), desktop, final=True)


def desktop_names(program, desktop, funcs, service_reads=None, desktop_records=False, *, sdk):
    # Read the staged editors only after their class relocations have
    # been removed. Group surviving probes by when they can first occur.
    # Preserve prior string order within each editor group and cold tail.
    editors = [stage['Elf']((program/n).read_bytes()) for n in stage['apps']]
    refs = {obj:bound['streams'](obj,funcs) for obj in editors}
    check(not desktop_records or service_reads is not None, 'desktop records require service reads')
    order = dict.fromkeys(range(desktop.ds[7]))
    probes = order.copy()
    def offset(i):
        return desktop.sy[i][0]
    for mode in ('eager','pending','all'):
        if mode != 'all':
            section = '.rela.dyn' if mode == 'eager' else '.rela.plt'
            ids = bound['reuse']['requests'](desktop,section)
            for i,_ in bound['probes'](desktop,ids):
                if i is not None:
                    order[i] = probes[i] = None
        names = (obj.names[i] for obj in editors for i in refs[obj][mode])
        hits = dict.fromkeys(bound['lookup']['walk'](desktop,names))
        probes.update(hits)
        if mode == 'pending':
            pending = list(probes)
        order.update(dict.fromkeys(sorted(hits,key=offset)))
    protected = set(order)
    order.update(dict.fromkeys(sorted(range(len(desktop.sy)),key=offset)))
    packed = desktop.pack({i:-j for j,i in enumerate(order)})
    if service_reads is None:
        return packed
    names = runpy.run_path(str(here/'desktop-names251.py'))
    records = (pending,list(probes)) if desktop_records else None
    return names['service_names'](program,packed,protected,service_reads,records,sdk=sdk)


def prepare(tree, sdk, service_reads=None, desktop_records=False):
    program, cohort, exe, excluded, targets = select(tree,sdk)
    _, funcs = calls['inventory'](program)
    totals = Counter()
    # Compute the surviving desktop requests before grouping the editor
    # names. The desktop string order then uses the finished editors.
    desktop = None
    for name in [main,*sorted(cohort)]:
        image = exe if name == main else stage['rel']['read_image'](program,name)
        # The three ABI address points are the only imported class slots.
        # For a sequence only bind pointers to its shared type slot.
        rows = list(addr['slots'](image,targets,shared_classes=True))
        if not rows:
            check(name != main, "missing desktop bindings")
            continue
        trial, fixed = addr['place'](image,targets,shared_classes=True)
        n, _, _ = audit['verify'](image,trial,exe,excluded,shared_classes=True)
        check(rows == fixed and n == len(rows), 'incomplete shared class placement')
        print(name, 'class slots', n, 'fewer eager names', len(image.now)-len(trial.now))
        totals.update(files=1,slots=n,names=len(image.now)-len(trial.now))
        if name == main:
            desktop = trial
            continue
        if name in stage['apps']:
            trial = editor_names(trial,desktop,funcs)
        yield name,trial.b
    check(totals['files'] and totals['names'], 'no shared class bindings')
    yield main,desktop_names(program,desktop,funcs,service_reads,desktop_records,sdk=sdk).b
    print('shared class totals', dict(totals))
