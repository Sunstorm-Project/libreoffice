# SPDX-License-Identifier: MPL-2.0
"""Compare the complete SS2 package with the same links before local binding."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'local-classes251.py'))
check, stage, addr = (ops[k] for k in ('check', 'stage', 'addr'))
manifest = runpy.run_path(str(here/'check-program251.py'))['manifest']
audit = ops['classes']['audit']


def verify_runtime_tail(before, after, desktop, clients):
    # Independently chase every bucket, including unsuccessful searches.
    # Check complete name spans through the trailing NUL at both UFS origins.
    lookup = ops['classes']['bound']['lookup']
    chains = dict(before.chains())
    count = before.word(before.sec['.hash'][4])
    def probes(names):
        ids = set()
        for key in names:
            for i in chains.get(lookup['bucket'](key,count), ()):
                ids.add(i)
                if before.names[i]==key and before.sy[i][-1]:
                    break
        return ids
    stable = before.now | before.plt
    for obj in (before,desktop):
        stable.update(probes(obj.names[i] for i in obj.now | obj.plt))
    check(all(before.sy[i]==after.sy[i] for i in stable), 'changed runtime prefix')
    restore = runpy.run_path(str(here/'check-shared-classes251.py'))['restore_names']
    check(restore(before,after).b==before.b, 'unexpected runtime directory edits')
    totals = Counter()
    for client, stream in clients.items():
        ids = probes(stream)
        for size, shift in ((4096,0),(8192,0),(8192,4096)):
            def pages(obj):
                result = set()
                for i in ids:
                    start = obj.ss[4]+obj.sy[i][0]+shift
                    result.update(range(start//size,(start+len(obj.names[i]))//size+1))
                return len(result)
            old, new = pages(before), pages(after)
            check(new<=old, ('runtime name footprint',client,size,shift,old,new))
            totals[size,shift,'before'] += old
            totals[size,shift,'after'] += new
    for size, shift in ((4096,0),(8192,0),(8192,4096)):
        old, new = totals[size,shift,'before'], totals[size,shift,'after']
        check(new<old, ('no runtime name gain',size,shift))
        print('runtime client name pages',size,shift,old,new)


def runtime_cost(desktop, old, new):
    # This provider also runs in tools without the desktop. The model
    # here is specifically the suite startup, with both lookup orders.
    bound = runpy.run_path(str(here/'bound-layout251.py'))
    def model(image):
        requests = bound['reuse']['requests']
        eager = requests(image,'.rela.dyn')
        all_ids = list(dict.fromkeys(eager + requests(image,'.rela.plt')))
        runs = {'eager':eager,'all':all_ids}
        return {key:costs for reverse in (False,True)
                for key,costs in bound['aligned'](desktop,image,runs,reverse)}
    before,after = model(old),model(new)
    check(before.keys()==after.keys() and len(before)==20,'runtime model coverage')
    results = Counter()
    for key,values in before.items():
        for a,b in zip(values,after[key],strict=True):
            check(b<=a,('runtime lookup regression',key,a,b))
            results['fewer' if b<a else 'same'] += 1
        if key[-2:]==('eager','desktop-first'):
            print('runtime lookup pages',*key,values,after[key])
    print('runtime lookup model',dict(results))


def check_owner_rules():
    decide = ops['direct_owner']
    provider = ('provider', (14, 4096, 16, 33, 0, 5), 1)
    client = ('client', (42, 0, 0, 17, 0, 0), 1)
    needs = {'client':{'provider'}}
    check(decide([client,provider], needs) == 'provider', 'valid direct import')
    invalid = [[client], [provider], [provider,client,client],
               [provider,client,('other',provider[1],1)],
               [provider,client,('other',client[1],1)]]
    for which, row in enumerate((provider,client)):
        for index, value in [(3, 16 if not which else 33), (4, 2)] + (
                [(1,1),(2,4),(3,18),(5,1)] if which else []):
            changed = list(row[1])
            changed[index] = value
            pair = [provider, client]
            pair[which] = (row[0],tuple(changed),1)
            invalid.append(pair)
        pair = [provider, client]
        pair[which] = (row[0],row[1],2)
        invalid.append(pair)
    check(all(decide(rows, {**needs,'other':set()}) is None for rows in invalid)
          and decide([provider,client], {'client':{'indirect'}}) is None,
          'unsafe direct import accepted')


def verify_dependents(tree, sdk, selected):
    # Rebuild ownership from the program headers, independent of the
    # section-based planner. Include standalone tools and both SAL paths.
    program = tree/'libreoffice/program'
    tools, outside = ops['classes']['services']['utilities'](tree,program,include_refs=True)
    libraries = {f.name:f for f in program.glob('*.so*') if f.is_file()
                 and f.name not in tools and f.name != 'libuno_sal.so.3'}
    outside.update(addr['scope'](tree,sdk,compared=libraries,include_refs=True))
    outside.update(stage['Executable']((program/stage['main']).read_bytes()).names)
    check(selected and not outside.intersection(selected), 'external class or tool reference')
    definitions, imports = Counter(), Counter()
    for lib, path in libraries.items():
        header = ops['classes']['services']['image'](path)
        hits = selected.keys() & {s.encode('ascii') for s in header.defs|header.refs|header.weak_refs}
        if not hits:
            continue
        image = stage['Elf'](path.read_bytes())
        counts = Counter(image.names)
        for i, key in enumerate(image.names):
            if key not in hits:
                continue
            owner, kind = selected[key]
            check(counts[key] == 1 and i >= image.ds[7] and stage['version'](image,i) == 1,
                  ('ambiguous dependency',lib,key))
            if lib == owner:
                check(header.soname == owner and key.decode('ascii') in header.defs,
                      'invalid defining library')
                definitions[key] += 1
            else:
                check(owner in header.needed and key.decode('ascii') in header.refs and
                      image.sy[i][1:] == (0,0,16+kind,0,0), 'invalid direct class consumer')
                imports[key] += 1
    check(definitions == Counter(selected.keys()) and imports.keys() == selected.keys(),
          'missing direct import or duplicate owner')
    print('verified direct consumer names',len(selected),'imports',sum(imports.values()))


def verify_helper(tree, sdk, name, old, new, isolated, slots):
    # Independent of the cohort counts: include every other library,
    # both SAL paths, the desktop, tools and their transitive SDK scope.
    program = tree/'libreoffice/program'
    outside = addr['scope'](tree,sdk,compared={name},include_refs=True)
    outside.update(ops['classes']['services']['utilities'](tree,program,include_refs=True)[1])
    outside.update(stage['Executable']((program/stage['main']).read_bytes()).names)
    selected = {key for _,key in slots.values()}
    check(selected <= isolated and not selected.intersection(outside),
          'external UDK reference')
    check(old.bytes('.rela.plt') == new.bytes('.rela.plt')
          and all(old.bytes(k)==new.bytes(k) for k in old.sec
                  if k in ('.dynsym','.dynstr','.hash') or k.startswith('.gnu.version')),
          'changed UDK lookup tables')
    ops['classes']['udk_definition'](new,name)
    counts = Counter(old.names)
    challenged = set()
    for v, info, _ in ops['records'](old):
        if v not in slots:
            continue
        i = info >> 8
        key = old.names[i]
        _, _, _, binding, other, section = old.sy[i]
        check(counts[key] == 1 and i >= old.ds[7] and section and not other
              and stage['version'](old,i) == 2 and
              ((binding == 33 and key.startswith((b'_ZTI',b'_ZTV',b'_ZTS'))) or
               (binding == 18 and i not in old.plt and key.startswith((b'_ZN',b'_ZTh',b'_ZTv')))),
              'invalid isolated UDK symbol')
        if binding in challenged:
            continue
        challenged.add(binding)
        # Reject a different version, a hidden version and a competing
        # owner. Check the patched image cannot carry a changed ABI.
        offset = old.sec['.gnu.version'][4] + 2*i
        for pos in (offset,offset+1):
            damaged = audit['flip'](old,pos)
            check(v not in ops['eligible'](damaged,isolated,name)[1], 'bound other UDK version')
        hidden = bytearray(old.b)
        hidden[offset] |= 128
        check(v not in ops['eligible'](type(old)(bytes(hidden)),isolated,name)[1],
              'bound hidden UDK version')
        audit['reject'](lambda: ops['verify'](old,new,isolated-{key},name),'local class count')
        audit['reject'](lambda: ops['verify'](old,audit['flip'](new,offset),isolated,name),
                        'changed outside local class relocations')
    check(challenged == {18,33}, 'missing UDK method or class test')
    print('verified isolated UDK',name,len(slots),len(selected))


def compare(control, candidate, *sdk):
    left, right = map(manifest, (control, candidate))
    check(left.keys() == right.keys() and all(left[k][1] == right[k][1] for k in left),
          'inventory or mode change')
    program, cohort, private = ops['owners'](control/'tree', sdk)
    check_owner_rules()
    isolated = ops['isolated_owners'](control/'tree',sdk)[2]
    dependent = {}
    direct = Counter()
    helpers = set()
    _, desktop_clients, _ = ops['classes']['clients'](control/'tree',sdk)
    # Independently exclude every other image when checking the runtime.
    # In particular a main-executable definition would preempt a weak
    # object in the runtime, even if the library is also used standalone.
    runtime = ops['runtime']
    elsewhere = addr['scope'](control/'tree',sdk,include_refs=True,compared={runtime})
    elsewhere.update(ops['classes']['services']['utilities'](
        control/'tree',program,include_refs=True)[1])
    elsewhere.update(stage['Executable']((program/stage['main']).read_bytes()).names)
    extra = Counter()
    shared = runpy.run_path(str(here/'check-shared-classes251.py'))
    _, funcs = ops['classes']['calls']['inventory'](program)
    desktop = stage['Executable']((program/stage['main']).read_bytes())
    changes = {k for k in left if left[k] != right[k]}
    checked = set()
    coverage = Counter()
    flip, reject = audit['flip'], audit['reject']
    for name in cohort:
        rel = Path('libreoffice/program')/name
        old = stage['rel']['read_image'](program, name)
        prefix, slots = ops['eligible'](old, private, name)
        if not slots:
            continue
        new = stage['rel']['read_image'](candidate/'tree'/rel.parent, name)
        shipped = new
        if name in stage['apps'] or name==runtime:
            # Infer both inverse permutations, keeping the candidate's
            # relocation values intact for the full ownership checks below.
            restored = shared['restore_names'](old,shared['restore_symbols'](old,new))
            expected = (ops['runtime_names'](restored,desktop) if name==runtime else
                        ops['classes']['editor_names'](restored,desktop,funcs))
            if name==runtime:
                clients = ops['runtime_clients'](program,desktop)
                check(clients==ops['runtime_clients'](candidate/'tree/libreoffice/program',desktop),
                      'runtime client imports changed')
                verify_runtime_tail(expected,new,desktop,clients)
                prefix_image,_ = ops['runtime_prefix'](expected,desktop,clients)
                verify_runtime_tail(prefix_image,new,desktop,clients)
                expected = ops['runtime_tail'](expected,desktop,clients)
            check(expected.b==new.b,'unexpected final lookup layout')
            new = restored
        count, symbols = ops['verify'](old, new, private, name)
        if name in ops['helpers']:
            verify_helper(control/'tree',sdk,name,old,new,isolated,slots)
            helpers.add(name)
        if name not in desktop_clients:
            extra.update(files=1,slots=count,names=symbols)
        if name==runtime:
            check(not elsewhere.intersection(key for _,key in slots.values()),
                  'preemptible runtime object')
            check(not set(ops['classes']['tables']).intersection(key for _,key in slots.values()),
                  'shared class runtime table')
            check(all(stage['version'](old,info>>8)==1 for v,info,_ in ops['records'](old)
                      if v in slots),'versioned runtime object')
            runtime_cost(desktop,old,shipped)
            extra.update(runtime_slots=count,runtime_names=symbols)
        if not checked or name==runtime:
            reject(lambda: ops['verify'](old, flip(new, old.sec['.text'][4]), private, name),
                   'changed outside local class relocations')
        # Independently reconstruct each new address from the named
        # definition and the original relocation. Challenge each kind
        # once with a competing provider and a changed addend.
        actual = {v:(j, d) for j, (v, _, d) in enumerate(
            ops['records'](new)[prefix:prefix + count], prefix)}
        for v, info, addend in ops['records'](old)[prefix:]:
            if v not in actual:
                continue
            i = info >> 8
            key = old.names[i]
            _, value, size, binding, other, section = old.sy[i]
            j, result = actual[v]
            if key not in isolated:
                check(dependent.setdefault(key,(name,binding & 15)) == (name,binding & 15),
                      'competing direct owners')
                direct[name] += 1
            check(section and not other and binding in (17, 33, 18, 34) and key in private
                  and result == value + addend and addend < size,
                  'unexpected local object resolution')
            if binding in (18,34):
                kind = 'method'
                data = old.sec['.data.rel.ro']
                check(info & 255 == 3 and not addend and i not in old.plt
                      and list(old.sec)[section]=='.text' and value%4==0
                      and data[3]<=v<=data[3]+data[5]-4 and not old.word(data[4]+v-data[3])
                      and sum(t==1 and flags==5 and va<=value and value+size<=va+length
                              for t,_,va,_,length,_,flags,_ in addr['loads'](old))==1,
                      'invalid private dispatch entry')
            elif addend:
                kind = 'vtable-interior'
                check(key.startswith(b'_ZTV') and info & 255 == 3
                      and addend % 4 == 0 and 8 <= addend <= size - 4,
                      'misplaced address point')
            elif key.startswith((b'_ZTV', b'_ZTS', b'_ZTI')):
                kind = 'class'
            else:
                check(info & 255 == 20 and not addend, 'non-GOT storage binding')
                if addr['sequence_type'](key):
                    kind = 'sequence'
                    check(binding == 33 and size == 4 and value % 4 == 0
                          and list(old.sec)[section] == '.bss'
                          and sum(t == 1 and flags & 6 == 6 and va + length <= value <= va + mem - 4
                                  for t, _, va, _, length, mem, flags, _ in addr['loads'](old)) == 1,
                          'private sequence cache outside zero fill')
                    if not coverage[kind]:
                        runpy.run_path(str(here/'check-shared-classes251.py'))['check_sequence'](
                            old, {key:(value, 1)}, module=True)
                elif key.startswith(b'_ZTT'):
                    kind = 'vtt'
                    check(binding == 33 and size % 4 == value % 4 == 0
                          and list(old.sec)[section] == '.data.rel.ro', 'private VTT storage')
                else:
                    kind = 'guard' if key.startswith(b'_ZGVZ') else 'storage'
            if not coverage[kind]:
                reject(lambda: ops['verify'](old, new, private - {key}, name), 'local class count')
                offset = old.sec['.rela.dyn'][4] + 12*j + 11
                reject(lambda: ops['verify'](old, flip(new, offset), private, name),
                       'incorrect base-relative class address')
            coverage[kind] += 1
        checked.add(rel)
        print(name, count, symbols)
    check(extra['runtime_names'] and extra['names']>extra['runtime_names'],
          'missing runtime or support library bindings')
    check(helpers == ops['helpers'], 'missing UDK bindings')
    verify_dependents(control/'tree', sdk, dependent)
    check(set(stage['apps']) <= direct.keys(), 'missing editor self bindings')
    print('verified additional direct slots',sum(direct.values()),dict(direct))
    print('verified additional self bindings', dict(extra))
    print('verified private module slots', dict(coverage))
    check({'method','vtable-interior', 'storage', 'guard', 'class', 'sequence', 'vtt'} == set(coverage),
          'incomplete private object coverage')
    check(checked and checked == changes, 'unexpected private class package delta')


def lookup_delta(previous, candidate):
    # Compare two fully audited final packages built from the same inputs.
    # Report misses separately from the mandatory pre-class comparison.
    left, right = manifest(previous), manifest(candidate)
    check(left.keys() == right.keys(), 'lookup inventory changed')
    root = Path('libreoffice/program')
    changed = sorted(path for path in left if left[path] != right[path])
    check(changed and all(path.parent == root and '.so' in path.name and
                          left[path][1] == right[path][1] for path in changed),
          'expected only library changes')
    program = previous/'tree'/root
    desktop = stage['Executable']((program/stage['main']).read_bytes())
    _, targets = ops['classes']['calls']['inventory'](program)
    bound = ops['classes']['bound']
    totals = Counter()
    for path in changed:
        def costs(package):
            image = stage['Elf']((package/'tree'/path).read_bytes())
            runs = (bound['streams'](image,targets) if path.name in stage['apps'] else
                    {'eager':bound['reuse']['requests'](image,'.rela.dyn')})
            return {key:values for reverse in (False,True)
                    for key,values in bound['aligned'](desktop,image,runs,reverse)}
        before, after = costs(previous), costs(candidate)
        check(before.keys() == after.keys(), 'different lookup streams')
        for key, old in before.items():
            new = after[key]
            if key[-2:] == ('eager','desktop-first'):
                check(all(y <= x for x,y in zip(old,new,strict=True)),
                      ('desktop-first eager regression', path, key, old, new))
                if key[0] == 4096:
                    print(path.name, old, new)
            for cap,x,y in zip(bound['caps'],old,new,strict=True):
                totals['fewer' if y < x else 'more' if y > x else 'same'] += 1
                if y > x:
                    print('increase',path.name,*key,cap,x,y)
    print('final package lookup comparison',dict(totals))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--lookup-delta']:
        lookup_delta(*map(Path,sys.argv[2:]))
    else:
        compare(*map(Path, sys.argv[1:]))
