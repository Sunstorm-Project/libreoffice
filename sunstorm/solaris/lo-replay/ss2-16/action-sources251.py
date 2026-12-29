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


def measure(vm, stage, folder):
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
    sections,rows = ranges(image,folder)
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
    print('action','origin','at_launch','section','owner','bytes',sep='\t')
    for row in measure(*map(Path,sys.argv[1:])):
        print(*row,sep='\t')
