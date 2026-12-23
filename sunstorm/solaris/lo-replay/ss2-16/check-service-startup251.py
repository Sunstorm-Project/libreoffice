"""Verify per-launch registration coverage and setup-only cache traffic."""
from pathlib import Path
import argparse
from collections import Counter
import re
import runpy
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
cost = runpy.run_path(str(here/'compare-cost251.py'))


def inventory(program):
    registry = program.parent/'share/registry'
    branches = b'sst-branch251' in (program/'libconfigmgrlo.so').read_bytes()
    key,expected = ('sst-branch251',261) if branches else ('sst-schema251',91)
    events = Counter()
    # Count the full record spans, including any indexed descendants.
    # They overlap and must not be interpreted as bytes read from disk.
    for f in [registry/'main.xcd', *registry.glob('*.tree251')]:
        raw = f.read_bytes()
        hits = re.finditer(rb' '+key.encode()+rb'="([1-9][0-9]{0,4})">',raw)
        groups = [g for g in ET.fromstring(raw).iter('group') if key in g.attrib]
        for group,hit in zip(groups,hits,strict=True):
            start = raw.rfind(b'<group ',0,hit.start())
            size = int(hit[1])
            end = hit.end()+size
            if (int(group.attrib[key]) != size or size > 65535 or start < 0
                    or raw[end:end+8] != b'</group>'):
                raise ValueError(('schema range',f))
            name = group.attrib['{http://openoffice.org/2001/registry}name']
            events[f.name,name,end+8-start] += 1
    if sum(events.values()) != expected:
        raise ValueError(('installed groups',sum(events.values()),expected))
    return events


def default_spans(program):
    # Only the component file and the full node length are logged. Reject
    # ambiguous lengths instead of attributing them to the wrong branch.
    if b'sst-default251' not in (program/'libconfigmgrlo.so').read_bytes():
        return {}
    registry = program.parent/'share/registry'
    result = {}
    for path in sorted(registry.glob('*.tree251')):
        data = path.read_bytes()
        nodes = [n for n in ET.fromstring(data).iter('node') if 'sst-default251' in n.attrib]
        tags = re.finditer(rb' sst-default251="([1-9][0-9]{0,4})">', data)
        for node, hit in zip(nodes, tags, strict=True):
            start = data.rfind(b'<node ', 0, hit.start())
            end = hit.end()+int(hit[1])
            key = path.name, end+7-start
            if (start < 0 or end-hit.end() > 65535 or data[end:end+7] != b'</node>'
                    or int(node.attrib['sst-default251']) != int(hit[1]) or key in result):
                raise ValueError(('component default span', key))
            result[key] = node.attrib['{http://openoffice.org/2001/registry}name']
    if len(result) != 14:
        raise ValueError(('installed component defaults', len(result)))
    return result


def default_uses(spans, raw):
    parents = set()
    uses = []
    for line in raw.splitlines():
        if line.startswith('ui251 '):
            parents.add(line[6:]+'.tree251')
        if line.startswith('defaults251 '):
            _, url, size = line.split()
            key = Path(url).name, int(size)
            if key not in spans or key[0] not in parents or key in uses:
                raise ValueError(('unexpected component defaults', line))
            uses.append(key)
    return [f.removesuffix('.tree251')+'/'+spans[f,n] for f,n in uses]


def verify_storage(key, storage, size, indexed, bank, ordered):
    if ordered:
        if not bank or any(row[-1:] != ['ordered'] for row in storage):
            raise ValueError((key, 'missing ordered service trace'))
        storage = [row[:-1] for row in storage]
    if [row[1] for row in storage] != ['init','dispose'] or storage[0][2:] != storage[1][2:]:
        raise ValueError((key, 'changed catalog storage', storage))
    packed_size,prefixes,wide,capacity,slots,rows = map(int,storage[0][2:])
    if bank:
        # The fourth number counts private name storage only.
        expected_rows = 896 * (12 if ordered else 16)
        if not indexed or (packed_size,prefixes,wide,capacity,slots,rows) != (35413,125,0,0,12288,expected_rows):
            raise ValueError((key, 'unexpected service name bank', storage))
    else:
        capacities = (36864,16384,14336) if indexed else (36864,24576,21504)
        if (not 0 < prefixes <= 255 or wide or not 0 < packed_size <= capacity < size
                or (capacity,slots,rows) != capacities):
            raise ValueError((key, 'invalid service storage', storage))
    print(key,'catalog storage',packed_size,prefixes,capacity,slots,rows)


def verify_factories(key, raw, initial, opened):
    rows = [ln.split() for ln in raw.splitlines() if ln.startswith('factory251 ')]
    if len(rows) != 2 or any(len(r) != 8 for r in rows):
        raise ValueError((key, 'missing constructor trace', rows))
    for row, phase, count in zip(rows, ('init','dispose'), (initial,opened), strict=True):
        size, capacity, literals, extended, active, allocated = map(int,row[2:])
        # SPARC32 std::shared_ptr occupies two words. Only first use adds
        # an active entry. The cache reserves 128 entries on first opening.
        expected = (1 << max(7,(count-1).bit_length())) * 8 if count else 0
        if (row[1] != phase or (size,capacity,literals,extended) != (5868,6144,0,0)
                or active != count or allocated != expected):
            raise ValueError((key, 'invalid constructor storage', row))
    print(key,'constructor storage',size,capacity,'active cache bytes',allocated)


def check_deferred(program, ufs, run, *, scanner=False, unused_ui=()):
    # Specific to the standard unsigned documents in paired-ufs251.sh.
    # Require the files to exist on disk. Removing features cannot pass.
    calc = runpy.run_path(str(here/'check-addins251.py'))['libraries']
    aggregate = {
        'Calc add-ins and reflection': calc,
        'document metadata': ['libunordflo.so', 'librdf-lo.so.0', 'librasqal-lo.so.3',
                              'libraptor2-lo.so.0', 'libxslt.so.1'],
        'registry providers': ['libsstlegacy.so', 'libsstidl.so', 'libstorelo.so',
                               'libreglo.so', 'libbootstraplo.so'],
        'database': ['libdbalo.so', 'libdbahsqllo.so'],
        'signing': ['libsstsign.so'],
        'hyphenation': ['libhyphenlo.so'],
    }
    if scanner:
        aggregate['scanner'] = ['libscnlo.so']
        # An idle, unregistered scanner would also have zero traffic.
        service = 'com.sun.star.scanner.ScannerManager'
        providers = [(component.get('uri', '').rsplit('/', 1)[-1], item.get('constructor'))
                     for xml in ('services.rdb', 'services/services.rdb')
                     for component in ET.parse(program/xml).getroot()
                     for item in component if item.get('name') == service
                     for alias in item if alias.tag.endswith('}service') and alias.get('name') == service]
        if providers != [('libscnlo.so', 'extensions_ScannerManager_get_implementation')]:
            raise ValueError(('review scanner registration', providers))
    prefix = cost['traffic']['prefix'] + 'libreoffice/program/'
    installed = {row.split('\t', 3)[3] for row in ufs.read_text().splitlines()}
    errors = []
    for path in unused_ui:
        if path.startswith('/') or '..' in Path(path).parts or not path.endswith('.ui'):
            raise ValueError(('invalid UI resource', path))
        relative = 'share/config/soffice.cfg/'+path
        key = cost['traffic']['prefix']+'libreoffice/'+relative
        if key not in installed or not (program.parent/relative).is_file():
            raise ValueError(('missing UI resource', path))
        hits = [(phase, path, reads[key]) for phase,(reads,*_) in run.items() if reads[key]]
        print(path, 'read bytes', sum(n for _,_,n in hits))
        errors.extend(hits)
    for label, names in aggregate.items():
        for name in names:
            if prefix+name not in installed or not (program/name).is_file():
                raise ValueError(('missing optional library', name))
        hits = [(phase, name, reads[prefix+name]) for phase,(reads,*_) in run.items()
                for name in names if reads[prefix+name]]
        print(label, 'read bytes', sum(n for _,_,n in hits))
        errors.extend(hits)
    if errors:
        raise ValueError(('optional reads in ordinary workload', errors))


def package_values(raw, tag, maximum):
    events = [row for row in raw.splitlines() if row.startswith(tag)]
    if events == [f'{tag} unregistered possible={maximum}']:
        return None
    pattern = re.escape(tag) + r' created=(\d+) possible=' + str(maximum)
    event = re.fullmatch(pattern, events[0]) if len(events)==1 else None
    if event is None or int(event[1]) > maximum:
        raise ValueError(('missing or invalid defaults count', tag, events))
    return int(event[1])


def drawing_values(raw):
    return package_values(raw, 'drawing251', 249)


def launch_context(raw, curve_ram):
    rows = raw.splitlines()
    pages = [i for i,s in enumerate(rows) if s.startswith('available251')]
    first = [i for i,s in enumerate(rows) if s == 'watch251 1']
    if len(pages) != 1 or len(first) != 1 or pages[0] >= first[0]:
        raise ValueError('missing, late or duplicate pre-launch memory sample')
    marker, size, total, free = rows[pages[0]].split()
    size, total, free = int(size), int(total), int(free)
    if (marker != 'available251' or size <= 0 or size % 1024 or size & (size-1)
            or not 0 <= free <= total or not 0 < size*total <= curve_ram*1024**2):
        raise ValueError('invalid physical page counts')
    messages = [s for s in rows if s.startswith('messages251')]
    if not messages or any(s != 'messages251 source=1' for s in messages):
        raise ValueError(('expected source messages in the English workload', messages))
    return size*total//1024, size*free//1024, len(messages)


def check(tree, install, vm, ufs, *, curve_ram=16, deferred=False, context=False, scanner=False, unused_ui=()):
    program = tree/'libreoffice/program'
    if context:
        image = (program/'soffice.bin').read_bytes()
        packages = []
        for tag, name, maximum in [('drawing251', 'drawing', 249),
                                   ('editdefaults251', 'EditEngine', 60)]:
            counts = (tag+' created=').encode() in image
            registration = f'{tag} unregistered possible={maximum}'.encode() in image
            if registration and not counts:
                raise ValueError(('missing default instrumentation', tag))
            if counts:
                packages.append((tag, name, maximum, registration))
        del image
    default_errors = []
    implementations = set()
    names = set()
    singleton_owners = set()
    singleton_entries = 0
    for xml in ('services.rdb','services/services.rdb'):
        for component in ET.parse(program/xml).getroot():
            for item in component:
                key = item.attrib['name']
                if key in implementations:
                    raise ValueError(('duplicate registration', key))
                implementations.add(key)
                names.add(key)
                for alias in item:
                    names.add(alias.attrib['name'])
                    if alias.tag.endswith('}singleton'):
                        singleton_owners.add(key)
                        singleton_entries += 1
    if not names or not all(s.isascii() for s in names):
        raise ValueError('review installed names')
    size = sum(len(n) for n in names)
    helper = (program/'libuno_cppuhelpergcc3.so.3').read_bytes()
    packed = b'storage251 %s' in helper
    indexed = b'factory251 %s' in helper
    if indexed and not packed:
        raise ValueError('missing name index')
    marker = b'storage251 %s %lu %lu %lu 0 %lu %lu'
    bank = marker in helper
    ordered = marker + b' ordered' in helper
    spans = default_spans(program)
    if packed:
        available = inventory(program)
    lines = (install/'serial.log').read_bytes().decode('ascii',errors='replace').splitlines()
    setup = [s.split()[2:] for s in lines if s.startswith(('cache251 build ','cache251 verify '))]
    files = [s for s in lines if s.startswith('dir251 ')]
    if (len(setup) != 2 or setup[0] != setup[1] or len(files) != 2*int(setup[0][0])
            or files[:len(files)//2] != files[len(files)//2:]):
        raise ValueError('missing or inconsistent font setup')
    caches = {s.split()[-1] for s in files}
    if len(caches) != int(setup[0][0]) or not all(n.startswith('/var/lo37-fc/') for n in caches):
        raise ValueError('unexpected native cache paths')
    installed_fonts = (program/'libsstfontrules.so').is_file()
    expected_dirs = {'fontdirs251 installed'}
    if installed_fonts and b'fontdirs251 local' in (program/'libfontconfig-lo.so.1.16.1').read_bytes():
        expected_dirs.add('fontdirs251 local')
    run = cost['measure'](vm, ufs, curve_ram=curve_ram)
    print('launch registrations singleton_records opened reused names_B added_services retired cache_read_B input_fonts_B')
    seen = set()
    for app,(folder,_,_) in cost['suite']['apps'].items():
        for mode in ('open','reopen'):
            key = app+'-'+mode
            raw = (vm/folder/(key+'.log')).read_bytes().decode('ascii',errors='replace')
            if context:
                total, free, domains = launch_context(raw, curve_ram)
                print(key, 'physical_KiB', total, 'available_before_exec_KiB', free,
                      'source_domains', domains)
                for tag, name, maximum, registration in packages:
                    try:
                        n = package_values(raw, tag, maximum)
                        if n is None:
                            if not registration:
                                raise ValueError('package does not report registration')
                            print(key, name, 'defaults package unregistered')
                        else:
                            print(key, name, 'defaults constructed', n, 'unrequested', maximum-n)
                    except ValueError as err:
                        default_errors.append((key, tag, str(err)))
            if installed_fonts:
                dirs = [s for s in raw.splitlines() if s.startswith('fontdirs251 ')]
                cache_events = [s.split() for s in raw.splitlines() if s.startswith('fontmap251 ')]
                if not dirs or set(dirs) != expected_dirs or not cache_events:
                    raise ValueError((key,'missing or unexpected font initialization',dirs))
                mapped = 0
                for _, method, length in cache_events:
                    n = int(length)
                    if n <= 0 or method != ('mapped' if n >= 1024 else 'read'):
                        raise ValueError((key,'unexpected font cache storage',method,n))
                    if method == 'mapped':
                        mapped += n
                if not mapped:
                    raise ValueError((key,'no mapped font caches'))
                print(key,'font directory parses',len(dirs),'mapped bytes including repeats',mapped)
            events = [line.split() for line in raw.splitlines() if line.startswith('catalog251 ')]
            if [row[1] for row in events] != ['init','dispose']:
                raise ValueError((key,'unexpected service indexing or expansion',events))
            init,end = [tuple(map(int,row[2:])) for row in events]
            total,opened,hits,used,added,retired = end
            if (total != len(implementations) or used != size or
                    init != (total,len(singleton_owners),singleton_entries-len(singleton_owners),size,0,0) or
                    not init[1] < opened < total or hits <= init[2]):
                raise ValueError((key,init,end))
            if packed:
                storage = [line.split() for line in raw.splitlines() if line.startswith('storage251 ')]
                verify_storage(key, storage, size, indexed, bank, ordered)
                if indexed:
                    verify_factories(key, raw, init[1], opened)
                observed = Counter()
                for line in raw.splitlines():
                    if line.startswith('schema251 '):
                        _, url, tail = line.split(' ',2)
                        group_name, length = tail.rsplit(' ',1)
                        observed[url.rsplit('/',1)[-1],group_name,int(length)] += 1
                if not observed or observed - available:
                    raise ValueError((key,'missing or unexpected schema loads',observed-available))
                print(key,'schema groups',sum(observed.values()),'of',sum(available.values()),
                      'span-bytes',sum(k[2]*n for k,n in observed.items()))
            if spans:
                used = default_uses(spans, raw)
                print(key, 'component defaults', len(used), 'of', len(spans), *used)
            reads = run[key][0]
            seen.update(caches.intersection(reads))
            print(key,total,init[1],opened,hits,used,added,retired,sum(reads[f] for f in caches),
                  sum(n for f,n in reads.items() if f.endswith(('.ttf','.pfa'))))
    for phase,(reads,*_) in run.items():
        if installed_fonts and any(k.endswith('/libsstfontrules.so') and n for k,n in reads.items()):
            raise ValueError((phase,'unexpected font rules provider traffic'))
        if any(k.endswith('/font-cache251') and n for k,n in reads.items()):
            raise ValueError((phase,'unexpected setup utility traffic'))
    if deferred or scanner or unused_ui:
        check_deferred(program, ufs, run, scanner=scanner, unused_ui=unused_ui)
    if seen != caches:
        raise ValueError(('no guest cache read for', caches-seen))
    if default_errors:
        raise ValueError(('defaults evidence incomplete', default_errors))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tree', 'install', 'vm', 'ufs'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--curve-ram', type=int, choices=(16, 32, 48, 64), default=16)
    parser.add_argument('--check-deferred', action='store_true',
                        help='verify unused providers in the standard three-editor workload')
    parser.add_argument('--unused-ui', action='append', default=[], metavar='RELATIVE_PATH',
                        help='also require an installed soffice.cfg resource to stay unread')
    parser.add_argument('--check-scanner', action='store_true',
                        help='include scanner reads in deferred checks for post-459 workloads')
    parser.add_argument('--check-launch-context', action='store_true',
                        help='require pre-launch physical memory and source-only message domains')
    args = parser.parse_args()
    check(args.tree, args.install, args.vm, args.ufs, curve_ram=args.curve_ram, deferred=args.check_deferred,
          context=args.check_launch_context, scanner=args.check_scanner, unused_ui=args.unused_ui)
