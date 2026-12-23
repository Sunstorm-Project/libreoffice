# SPDX-License-Identifier: MPL-2.0
"""Count UFS overlap with the private registry tables. Includes read-ahead."""
from collections import Counter
from pathlib import Path
import argparse
import runpy
import struct

here = Path(__file__).resolve().parent
media = here.parent/'media251'
traffic = runpy.run_path(str(here/'suite-traffic251.py'))
sections = runpy.run_path(str(here/'core-traffic251.py'))['sections']
apps = ('calc','writer','draw')
config = 'libconfigmgrlo.so'
services = 'libuno_cppuhelpergcc3.so.3'
base = traffic['prefix']+'libreoffice/program/'


def tables(tree, *, legacy=False):
    """Reconstruct offsets independently using the SPARC32 SAL literal ABI."""
    program = tree/'libreoffice/program'
    words = runpy.run_path(str(media/'registry-words251.py'))
    keys = words['words' if legacy else 'names'](tree/'libreoffice/share/registry')
    slots = 1 << (len(keys)*3//2).bit_length()
    index = bytearray(slots*4)
    names = bytearray()
    for key in keys:
        h = words['hash_code'](key)
        i = (h ^ (h >> 16)) % slots
        while index[4*i] or index[4*i+1]:
            i = (i+1) % slots
        struct.pack_into('>HH',index,4*i,(h >> 16)|1,len(names))
        names.extend(struct.pack('>II',0x40000000,len(key)))
        names.extend((key+'\0').encode('utf-16be'))
        names.extend(bytes(-len(names)%4))
    data, offsets, starts = runpy.run_path(str(media/'service-bank251.py'))['dictionary'](program)
    blobs = {config: {'literals':names,'tags':index},
             services: {'names':data,'prefixes':struct.pack('>'+str(len(offsets))+'H',*offsets),
                        'buckets':struct.pack('>'+str(len(starts))+'H',*starts)}}
    result = {}
    for file, entries in blobs.items():
        image = (program/file).read_bytes()
        (start, end), = ((i,j) for i,j,n in sections(image) if n == '.rodata')
        spans = []
        for label, table in entries.items():
            pos = image.find(table)
            if pos < start or pos+len(table)>end or image.count(table)!=1:
                raise ValueError(('unmatched installed table', file, label))
            spans.append((pos,pos+len(table),label))
        spans.sort()
        if any(b>c for (_,b,_),(c,_,_) in zip(spans,spans[1:])):
            raise ValueError('overlapping tables')
        result[file] = spans
    return result


def ranges(path, tables):
    # Split just these two files at table boundaries. A 512-byte read can
    # include unaligned table tails and unrelated bytes. Charge each once.
    blocks = {}
    for line in path.read_text().splitlines():
        sector, length, offset, name = line.split('\t',3)
        if name.startswith(base) and name[len(base):] in tables:
            blocks[int(sector)] = (name[len(base):], int(offset))
    coverage = Counter()
    mapped = set()
    for start, stop, category in traffic['extents'](path, False):
        if start not in blocks:
            yield start,stop,category
            continue
        file, origin = blocks[start]
        length = stop-start
        if min(start,origin)<0 or (start|length|origin)%512:
            raise ValueError('invalid UFS alignment')
        for pos in range(origin,origin+length,512):
            if (file,pos) in mapped:
                raise ValueError(('duplicate file sector',file,pos))
            mapped.add((file,pos))
            offset = start+pos-origin
            cuts = {pos,pos+512}
            for a,b,_ in tables[file]:
                cuts.update(x for x in (a,b) if pos<x<pos+512)
            points = sorted(cuts)
            for left,right in zip(points,points[1:]):
                part = next((key for a,b,key in tables[file] if a<=left<b),'rest')
                coverage[file,part] += right-left
                yield offset+left-pos,offset+right-pos,(file,part,left,right)
    for file, entries in tables.items():
        for a,b,label in entries:
            if coverage[file,label] != b-a:
                raise ValueError(('incomplete table coverage',file,label))


def measure(vm, path, regions):
    spans = list(ranges(path,regions))
    reads = Counter()
    again = Counter()
    seen = set()
    def collect(tag, values):
        app, step = tag.split('-',1)
        if app not in apps or step == 'open-start':
            return
        group = ('launch' if step in ('open','reopen') else
                 'save' if step=='save' else 'exit' if step.endswith('-exit') else
                 'between' if step=='reopen-start' else 'interaction')
        for key,size in values.items():
            if not isinstance(key,tuple):
                continue
            file,part,a,b = key
            count,leftover = divmod(size,b-a)
            if leftover or count<1:
                raise ValueError(('partial sector',tag,key,size))
            row = (app,group,file,part)
            reads[row] += size
            if group=='launch':
                # Each launch has its own initial read of the same file bytes.
                if (tag,key) in seen:
                    raise ValueError(('duplicate launch',tag))
                seen.add((tag,key))
                again[row] += (count-1)*(b-a)
    traffic['report'](vm,spans,apps,False,emit=False,on_checkpoint=collect)
    # Cross-check all component bytes against independent whole-file and
    # sector accounting. Neither reference uses the new inline table cuts.
    cost = runpy.run_path(str(here/'compare-cost251.py'))['measure'](vm,path)
    launch = runpy.run_path(str(here/'startup-reuse251.py'))['measure'](
        path,vm,launch_only=True)
    for file in regions:
        key = base+file
        for app in apps:
            whole = sum(row[0][key] for tag,row in cost.items() if tag.startswith(app+'-'))
            sectors = [v for (a,phase,offset),v in launch[key].items() if a==app]
            def check(counts, group, expected):
                observed = sum(v for (a,g,f,_),v in counts.items()
                               if a==app and f==file and (group is None or group==g))
                if observed!=expected:
                    raise ValueError((app,file,group,observed,expected))
            check(reads,None,whole)
            check(reads,'launch',sum(sectors))
            check(again,'launch',sum(sectors)-512*len(sectors))
    return reads,again


def report(tree,path,vm, *, legacy=False):
    regions = tables(tree, legacy=legacy)
    reads,again = measure(vm,path,regions)
    print('file part size_B launch_B launch_repeat_B interaction_B save_B exit_B between_B')
    for file, entries in regions.items():
        for label,length in [(k,b-a) for a,b,k in entries]+[('rest','-')]:
            def total(group, counts=reads):
                return sum(counts[a,group,file,label] for a in apps)
            print(file,label,length,total('launch'),total('launch',again),
                  *(total(k) for k in ('interaction','save','exit','between')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('tree','map','vm'):
        parser.add_argument(key,type=Path)
    parser.add_argument("--legacy-words", action="store_true", help="pre-452 configuration dictionary")
    args = parser.parse_args()
    report(args.tree,args.map,args.vm,legacy=args.legacy_words)
