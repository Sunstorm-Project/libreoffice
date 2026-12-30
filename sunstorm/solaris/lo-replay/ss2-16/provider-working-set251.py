# SPDX-License-Identifier: MPL-2.0
"""Join SS2 package dependencies, pldd observations and UFS bytes by launch.

No mapping implies a service call, nor does disk traffic measure residency.
"""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here.parent/'media251/check-program251.py'))
observer = runpy.run_path(str(here/'provider-libraries251.py'))
traffic = runpy.run_path(str(here/'suite-traffic251.py'))
require = audit['require']
editors = observer['editors']
program = Path('libreoffice/program')
sal = 'libuno_sal.so.3'


def closure(edges, root):
    pending = [root]
    found = set()
    while pending:
        node = pending.pop()
        if node not in found:
            found.add(node)
            pending.extend(edges[node]-found)
    return found


def inventory(package, capture):
    require((capture/'test-mode.txt').read_text().splitlines()==[
        'ram_MiB=64','role=ui-development','disk_bytes_per_second=4194304'],
        'expected SS2 development capture')
    provenance = (capture/'provenance305.txt').read_text().splitlines()
    for path,line in zip([package/'SHA256SUMS',capture/'map.tsv'],provenance[:2],strict=True):
        require(sha256(path.read_bytes()).hexdigest()==line.split()[0],('different capture',path))
    files = audit['manifest'](package)
    paths = {p.name:p for p in files if p.parent==program
             and ('.so' in p.name or p.name=='soffice.bin')}
    paths[sal] = Path('pipewake')/sal
    edges = {name:audit['Image'](package/'tree'/path).needed & paths.keys()
             for name,path in paths.items()}
    return paths,edges


def reads(capture, paths):
    blockmap = capture/'map.tsv'
    targets = {traffic['prefix']+str(path):name for name,path in paths.items()}
    offsets = {}
    for row in blockmap.read_text().splitlines():
        offset,_,_,name = row.split('\t',3)
        offsets[int(offset)] = name
    require(targets.keys()<=set(offsets.values()),'missing package files on UFS')
    spans = [(a,b,offsets[a]) for a,b,_ in traffic['extents'](blockmap,False)]
    result = Counter()
    def checkpoint(tag,values):
        app,step = tag.split('-',1)
        phase = next((k for k,v in traffic['stages'].items() if step in v),None)
        if phase is None:
            return
        mode = 'reopen' if step.startswith('reopen') or step=='end' else 'open'
        for path,size in values.items():
            if path in targets:
                result[app,mode,targets[path],phase] += size
    traffic['report'](capture,spans,list(editors),False,emit=False,on_checkpoint=checkpoint)
    return result


def events(samples, edges):
    rows = {}
    last = set()
    for first,stop,tag,names in samples:
        require(names<=edges.keys(),('unrecognized library',names-edges.keys()))
        for name in names|last:
            row = rows.setdefault(name,[0,0,0,'-','-'])
            if name in names:
                row[0] += 1
                if name not in last:
                    row[1] += 1
                    if row[3]=='-':
                        row[3] = f'{first}-{stop}@{tag}'
            else:
                row[2] += 1
                row[4] = f'{first}-{stop}@{tag}'
        last = names
    return rows


def report(package,capture,disk_only):
    paths,edges = inventory(package,capture)
    disk = reads(capture,paths)
    startup = closure(edges,'soffice.bin')
    print('app','launch','library','link_scope','observations','present','entries',
          'departures','first_seen','last_departure',*traffic['stages'],sep='\t')
    for app,editor in editors.items():
        local = closure(edges,editor)
        folder = capture/('results' if app=='calc' else 'warm-'+app)
        for mode in ('open','reopen'):
            if not disk_only:
                samples = observer['snapshots'](folder/(app+'-'+mode),app,complete=True)
                rows = events(samples,edges)
            for name in sorted(paths):
                scope = 'desktop' if name in startup else 'editor' if name in local else 'other'
                if disk_only or name=='soffice.bin':
                    seen = ['-']*6
                else:
                    seen = [len(samples),*rows.get(name,[0,0,0,'-','-'])]
                print(app,mode,name,scope,*seen,
                      *(disk[app,mode,name,k] for k in traffic['stages']),sep='\t')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--disk-only',action='store_true',
                        help='explicitly omit mappings for historical filtered captures')
    options = parser.parse_args()
    report(options.package,options.capture,options.disk_only)
