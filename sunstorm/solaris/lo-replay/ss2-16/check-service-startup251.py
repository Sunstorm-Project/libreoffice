"""Verify per-launch registration coverage and setup-only cache traffic."""
from pathlib import Path
from collections import Counter
import re
import runpy
import sys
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


def check(tree, install, vm, ufs):
    program = tree/'libreoffice/program'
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
    capacities = (36864,16384,14336) if indexed else (36864,24576,21504)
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
    run = cost['measure'](vm, ufs)
    print('launch registrations singleton_records opened reused names_B added_services retired cache_read_B input_fonts_B')
    seen = set()
    for app,(folder,_,_) in cost['suite']['apps'].items():
        for mode in ('open','reopen'):
            key = app+'-'+mode
            raw = (vm/folder/(key+'.log')).read_bytes().decode('ascii',errors='replace')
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
                if [row[1] for row in storage] != ['init','dispose'] or storage[0][2:] != storage[1][2:]:
                    raise ValueError((key, 'changed catalog storage', storage))
                packed_size,prefixes,wide,byte_capacity,slots,rows = map(int,storage[0][2:])
                if (not 0 < prefixes <= 255 or wide or not 0 < packed_size <= byte_capacity < size
                        or (byte_capacity,slots,rows) != capacities):
                    raise ValueError((key, 'invalid service storage', storage))
                print(key,'catalog storage',packed_size,prefixes,byte_capacity,slots,rows)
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
            reads = run[key][0]
            seen.update(caches.intersection(reads))
            print(key,total,init[1],opened,hits,used,added,retired,sum(reads[f] for f in caches),
                  sum(n for f,n in reads.items() if f.endswith(('.ttf','.pfa'))))
    for phase,(reads,*_) in run.items():
        if any(k.endswith('/font-cache251') and n for k,n in reads.items()):
            raise ValueError((phase,'unexpected setup utility traffic'))
    if seen != caches:
        raise ValueError(('no guest cache read for', caches-seen))


if __name__ == '__main__':
    check(*map(Path,sys.argv[1:]))
