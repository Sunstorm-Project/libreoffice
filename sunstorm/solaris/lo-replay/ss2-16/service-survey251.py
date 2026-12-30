# SPDX-License-Identifier: MPL-2.0
"""Join service requests, mounted providers and UFS traffic for the nine-launch survey.

A mapping is a sample, not a resident-page count. Reads include read-ahead
and other processes. A reused service is not another factory invocation.
"""
from collections import Counter, defaultdict
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
service = runpy.run_path(str(here/'service-activity251.py'))
providers = service['providers']
reuse = runpy.run_path(str(here/'startup-reuse251.py'))
traffic = reuse['traffic']
audit = providers['plan']['core']['audit']
require = audit['require']


def verify(vm, package):
    require(not vm.is_symlink() and not any(p.is_symlink() for p in vm.rglob('*')),
            'unexpected capture link')
    seen = set()
    for line in (vm/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ',1)
        rel = Path(name)
        require(not rel.is_absolute() and '..' not in rel.parts and rel not in seen, name)
        require(sha256((vm/rel).read_bytes()).hexdigest()==digest, name)
        seen.add(rel)
    require(seen=={p.relative_to(vm) for p in vm.rglob('*') if p.is_file()}-{Path('SHA256SUMS')},
            'capture inventory')
    receipt = (vm/'provenance305.txt').read_text().splitlines()
    require(len(receipt)==3,'disk receipt')
    for path,line in zip((package/'SHA256SUMS',vm/'map.tsv'),receipt):
        require(sha256(path.read_bytes()).hexdigest()==line.split('  ',1)[0],path)
    audit['manifest'](package)
    require((vm/'test-mode.txt').read_text().splitlines()[:3]==[
        'ram_MiB=64','role=ui-development','disk_bytes_per_second=4194304'], 'development survey only')


def owners(program):
    registry = {}
    for file in ('services.rdb','services/services.rdb'):
        for component in ET.parse(program/file).getroot():
            name = component.attrib['uri'].rsplit('/',1)[-1]
            for impl in component:
                key = impl.attrib['name']
                require(key not in registry,('ambiguous implementation',key))
                registry[key] = name
    return registry


def counts(lines, registry):
    totals = defaultdict(Counter)
    requests = Counter()
    for row in csv.DictReader(lines,delimiter='\t'):
        key = row['implementation']
        values = {k:int(row[k]) for k in service['kinds']}
        requests[key] += values['plain']+values['args']+values['reuse']-values['returned']-values['empty']
        totals[registry.get(key,'[unregistered]')].update(values)
    require(requests and not any(requests.values()), ('unmatched requests',dict(+requests),dict(-requests)))
    return totals


def disk(vm):
    # Require exact launch and checkpoint order. The sampler emits multiple
    # rows per phase. A phase must never resume after its successor.
    expected = []
    for app in reuse['apps']:
        phases = ['new-start','new','new-exit','open-start','open',*providers['phase']['edits'][app],
                  'home','down','back','save','open-exit','reopen-start','reopen']
        if app=='writer':
            phases.append('end')
        expected.extend(app+'-'+p for p in [*phases,'reopen-exit'])
    actual = []
    for label,_ in traffic['read_samples'](vm/'symbol-io.tsv'):
        if not actual or label!=actual[-1]:
            actual.append(label)
    require(actual==expected,'incomplete or reordered service checkpoints')
    return traffic['report'](vm,reuse['sector_ranges'](vm/'map.tsv'),reuse['apps'],
                             False,False,service_survey=True)


def reads(values):
    result = Counter()
    for k,size in values.items():
        if isinstance(k,tuple):
            name,offset = k
            require(not (offset%512 or size%512),'partial package sector')
            path = Path(name).relative_to(traffic['prefix'])
            if path.name=='libuno_sal.so.3':
                require(path==Path('pipewake/libuno_sal.so.3'), 'inactive SAL read')
            if path.parent==Path('libreoffice/program') or path==Path('pipewake/libuno_sal.so.3'):
                result[path.name] += size
            else:
                result['[package data]'] += size
        else:
            result['['+k+']'] += size
    require(sum(result.values())==sum(values.values()), 'lost read bytes')
    return result


def demand_groups(program):
    plan = providers['plan']
    groups = plan['inventory']()
    registered = defaultdict(list)
    for attrs,_,ctor in plan['rows']((program/plan['registry']).read_bytes()):
        registered[attrs['uri']].append(ctor)
    for name,group in groups.items():
        require(Counter(registered[plan['prefix']+name])==Counter(group.values())
                and (program/name).is_file(), ('wrong provider package',name))
    return groups


def demand_rows(launch,lines,registry,snaps,values,groups):
    # A constructor is observed after activation. The samples cannot time
    # dlopen or prove that an unsampled module was never resident.
    intervals = defaultdict(Counter)
    for row in csv.DictReader(lines,delimiter='\t'):
        name = registry.get(row['implementation'])
        n = int(row['plain'])+int(row['args'])+int(row['reuse'])
        if n and name in groups:
            intervals[name][row['interval']] += n
    for name in sorted(groups):
        requests = intervals[name]
        hits = [(first,last,tag) for first,last,tag,names in snaps if name in names]
        def point(sample):
            first,last,tag = sample
            return f'{first}-{last}@{tag}'
        state = ('requested' if hits else 'unsampled') if requests else (
                'mapped-without-request' if hits else 'unobserved')
        yield (launch,name,state,sum(requests.values()),
               ','.join(f'{tag}={n}' for tag,n in requests.items()) or '-',
               len(hits),point(hits[0]) if hits else '-',point(hits[-1]) if hits else '-',
               values[name])


def phase_rows(base,app,phases,lines,io):
    # The driver marks cumulative serial offsets and disk counters together.
    # Sampled peaks and end counters are not the time to first editable frame.
    _, samples, tags, points = providers['launch'](base,app)
    groups = {step:group for group,steps in traffic['stages'].items() for step in steps}
    groups.update(new='new',exit=phases[-1])
    ends = {}
    for tag,(index,_) in zip(tags,points,strict=True):
        ends[groups[tag.removeprefix(app+'-')]] = index + 1
    ends[phases[-1]] = len(samples)
    require(tuple(ends)==phases,('phase boundaries',base))
    calls = defaultdict(Counter)
    for row in csv.DictReader(lines,delimiter='\t'):
        group = groups[row['interval']]
        require(group in ends,('service phase',row))
        calls[group].update({k:int(row[k]) for k in service['kinds']})

    # Reset only on a new process. File+offset distinguishes sectors across
    # extents. A later phase can reread sectors first fetched during startup.
    seen = set()
    start = cpu = major = 0
    for phase,stop in ends.items():
        window = samples[start:stop]
        require(window,('empty sample interval',base,phase))
        end = window[-1]
        total_cpu = end[4]+end[5]
        values = io[app,phase]
        package = repeated = 0
        for key,size in values.items():
            if isinstance(key,tuple):
                require(size>=512 and size%512==0 and key[1]%512==0,('invalid sector',key,size))
                package += size
                repeated += size if key in seen else size-512
                seen.add(key)
        c = calls[phase]
        yield (base.name,phase,c['plain']+c['args'],c['reuse'],c['empty'],len(window),
               max(r[1] for r in window),end[1],max(r[3] for r in window),end[3],
               total_cpu-cpu,end[7]-major,sum(values.values()),values['swap'],package,repeated)
        start,cpu,major = stop,total_cpu,end[7]


def survey(vm,package,detail,*,demand=False,by_phase=False):
    verify(vm,package)
    registry = owners(package/'tree/libreoffice/program')
    io = disk(vm)
    if by_phase:
        yield ('launch','phase','factory','reuse','empty','samples','peak_rss_KiB','last_rss_KiB',
               'peak_brk_KiB','last_brk_KiB','cpu_ms','major','guest_read_bytes','swap_read_bytes',
               'package_read_bytes','repeated_package_bytes')
    elif demand:
        groups = demand_groups(package/'tree/libreoffice/program')
        yield 'launch','library','observation','requests','intervals','mapped_samples','first_map','last_map','read_bytes'
    elif detail:
        yield 'launch','library','factory','reuse','empty','mapped_samples','samples','read_bytes'
    else:
        yield 'launch','factory','reuse','empty','mapped_libraries','samples','rss_KiB','brk_KiB','cpu_ms','major','guest_read_bytes','swap_read_bytes'
    for app in reuse['apps']:
        for mode,phases in [('new',('new','new-exit')),('open',('open','edit','scroll','save','open-exit')),
                            ('reopen',('reopen','reopen-exit'))]:
            folder = 'new-'+app if mode=='new' else 'results' if app=='calc' else 'warm-'+app
            base = vm/folder/(app+'-'+mode)
            lines = list(service['report'](base))
            require(lines==base.with_suffix('.uno.tsv').read_text().splitlines(),base)
            services = counts(lines,registry)
            snaps = providers['snapshots'](base,app,complete=True)
            if by_phase:
                yield from phase_rows(base,app,phases,lines,io)
                continue
            mapped = Counter(name for *_,names in snaps for name in names)
            values = Counter()
            for phase in phases:
                values.update(reads(io[app,phase]))
            if demand:
                yield from demand_rows(base.name,lines,registry,snaps,values,groups)
            elif detail:
                for name in sorted(services.keys()|mapped.keys()|values.keys()):
                    c = services[name]
                    yield (base.name,name,c['plain']+c['args'],c['reuse'],c['empty'],
                           mapped[name],len(snaps),values[name])
            else:
                samples = providers['launch'](base,app)[1]
                c = sum(services.values(),Counter())
                yield (base.name,c['plain']+c['args'],c['reuse'],c['empty'],len(mapped),len(snaps),
                       max(r[1] for r in samples),max(r[3] for r in samples),
                       samples[-1][4]+samples[-1][5],samples[-1][7],sum(values.values()),values['[swap]'])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('capture',type=Path)
    parser.add_argument('package',type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--libraries',action='store_true')
    modes.add_argument('--demand',action='store_true')
    modes.add_argument('--phases',action='store_true')
    args = parser.parse_args()
    for row in list(survey(args.capture,args.package,args.libraries,demand=args.demand,by_phase=args.phases)):
        print(*row,sep='\t')
