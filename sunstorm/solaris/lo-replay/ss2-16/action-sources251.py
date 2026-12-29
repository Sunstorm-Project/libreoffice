# SPDX-License-Identifier: MPL-2.0
"""Split desktop read traffic at operation, ELF and source boundaries.

A read includes possible read-ahead. The object owning a byte does not
identify the caller. Only compare captures against their installed package.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
phase = runpy.run_path(str(here/'phase-reuse251.py'))
owners = runpy.run_path(str(here.parent/'media251/constant-owners251.py'))
core = owners['core']
target = phase['prefix']+'program/soffice.bin'


def ranges(image, folder):
    sections, objects = core['layout'](image, folder/'class.link')
    constants = owners['read'](image,folder/'constants.gz')
    rows = [(a,b,('.text',obj.split('/objects/')[-1])) for a,b,obj in objects]
    rows.extend(constants)
    covered = {'.text',*owners['kinds']}
    rows.extend((a,b,(name,'-')) for a,b,name in sections if name not in covered)
    rows.sort()
    if any(a[1]>b[0] for a,b in zip(rows,rows[1:])):
        raise ValueError('overlapping section ownership')
    return sections, rows


def attribute(sections, rows, counts):
    detail = core['attribute'](rows, counts)
    detail['[outside]','-'] = detail.pop('[outside]',0)
    check = Counter()
    for (section,_),size in detail.items():
        check[section] += size
    if check != core['attribute'](sections,counts) or sum(check.values())!=sum(counts.values()):
        raise ValueError('unbalanced section ownership')
    return detail


def verified_ranges(vm, stage, folder):
    blockmap = vm/'map.tsv'
    manifest = stage/'SHA256SUMS'
    for path,line in zip((manifest,blockmap),(vm/'provenance305.txt').read_text().splitlines()[:2],strict=True):
        if sha256(path.read_bytes()).hexdigest()!=line.split()[0]:
            raise ValueError(('capture mismatch',path))
    name = 'libreoffice/program/soffice.bin'
    image = (stage/'tree'/name).read_bytes()
    if sha256(image).hexdigest()+'  '+name not in manifest.read_text().splitlines():
        raise ValueError('wrong desktop executable')
    receipt = ''.join(f'{sha256((folder/f).read_bytes()).hexdigest()}  {f}\n'
                      for f in ('class.link','constants.gz'))
    if receipt!=(folder/'SHA256SUMS').read_text():
        raise ValueError('changed desktop map transfer')
    return ranges(image,folder)


def launch_frequency(vm, stage, folder):
    """Split per-launch file sectors at section and object boundaries.

    A bin with N fetches contributes one distinct span and N-1 repeats.
    Charge read-ahead to its byte range, without inferring execution.
    """
    desktop = verified_ranges(vm,stage,folder)
    hashes = {name:digest for digest,name in
              (line.split('  ',1) for line in (stage/'SHA256SUMS').read_text().splitlines())}
    reuse = runpy.run_path(str(here/'startup-reuse251.py'))
    files = reuse['measure'](vm/'map.tsv',vm,launch_only=True)
    expected = reuse['distribution'](files)
    sector = reuse['sector']
    for path,records in sorted(files.items()):
        if not path.startswith(phase['prefix']):
            continue
        name = path.removeprefix(phase['prefix'])
        rel = 'libreoffice/'+name
        if rel not in hashes or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError(('unlisted installation file',name))
        if path == target:
            sections,rows = desktop
        else:
            data = (stage/'tree'/rel).read_bytes()
            if sha256(data).hexdigest()!=hashes[rel]:
                raise ValueError(('changed installation file',name))
            sections = sorted(core['sections'](data)) if data.startswith(b'\x7fELF') else []
            rows = [(a,b,(kind,'-')) for a,b,kind in sections]
        bins = defaultdict(Counter)
        for (app,mode,pos),size in records.items():
            bins[app,mode,size//sector][pos,sector] = sector
        for (app,mode,n),offsets in sorted(bins.items()):
            detail = attribute(sections,rows,offsets)
            if sum(detail.values()) != expected[app,mode,name][n]:
                raise ValueError(('frequency mismatch',app,mode,name,n))
            for (section,obj),size in sorted(detail.items()):
                if size:
                    yield app,mode,name,n,section,obj,size,(n-1)*size


def measure(vm, stage, folder):
    blockmap = vm/'map.tsv'
    sections,rows = verified_ranges(vm,stage,folder)
    reads = defaultdict(Counter)

    def collect(tag,file,offset,reason,opened):
        if file==target and tag.split('-',1)[1] not in phase['launches']:
            reads[tag,reason,opened][offset,phase['sector']] += phase['sector']

    _,files = phase['measure'](vm,blockmap,on_sector=collect)
    totals = defaultdict(Counter)
    for (tag,reason,opened),counts in reads.items():
        total = sum(counts.values())
        totals[tag][reason] += total
        if opened:
            totals[tag]['also_at_launch'] += total
    for tag,items in files.items():
        if tag.split('-',1)[1] not in phase['launches']:
            for key in (*phase['columns'],'also_at_launch'):
                if totals[tag][key]!=items.get(target,Counter())[key]:
                    raise ValueError(('wrong action total',tag,key))
    for key,counts in reads.items():
        for source,size in attribute(sections,rows,counts).items():
            if size:
                yield (*key,*source,size)


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    parser.add_argument('stage',type=Path)
    parser.add_argument('owners',type=Path)
    parser.add_argument('--launch-frequency',action='store_true',
                        help='group all installed files by launch sector frequency')
    args = parser.parse_args()
    if args.launch_frequency:
        report = launch_frequency
        print('app','phase','path','fetches','section','owner','distinct_B','repeat_B',sep='\t')
    else:
        report = measure
        print('action','origin','at_launch','section','owner','bytes',sep='\t')
    for row in report(args.capture,args.stage,args.owners):
        print(*row,sep='\t')
