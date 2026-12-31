# SPDX-License-Identifier: MPL-2.0
"""Join an editor phase QEMU trace to the verified installation.

Report block entries, not cycles. The emulator sees all processes.
Only assign symbols with nonzero, covering ELF function ranges.
"""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import runpy
import struct

here = Path(__file__).resolve().parent
trace = runpy.run_path(str(here/'executed251.py'))
profile = runpy.run_path(str(here/'text-profile251.py'))


def functions(data):
    start, = struct.unpack_from('>I',data,32)
    size,count = struct.unpack_from('>HH',data,46)
    headers = list(struct.iter_unpack('>10I',data[start:start+size*count]))
    names = {}
    for section in headers:
        if section[1] not in (2,11):
            continue
        off,length,link = section[4:7]
        pool = headers[link][4]
        for name,value,n,info,_,index in struct.iter_unpack('>IIIBBH',data[off:off+length]):
            if not index or not n or info&15 != 2:
                continue
            label = data[pool+name:data.index(0,pool+name)].decode()
            names.setdefault(value,(value+n,label))
    return names


def linkage(data):
    """SPARC ELF32 R_SPARC_JMP_SLOT offsets identify PLT destinations."""
    start, = struct.unpack_from('>I', data, 32)
    size, count = struct.unpack_from('>HH', data, 46)
    sections = list(struct.iter_unpack('>10I', data[start:start+size*count]))
    result = {}
    for section in sections:
        if section[1] != 4:  # SHT_RELA
            continue
        offset, length, link = section[4:7]
        symbols = sections[link]
        pool = sections[symbols[6]]
        for target, info, _ in struct.iter_unpack('>III', data[offset:offset+length]):
            if info & 255 != 21:  # R_SPARC_JMP_SLOT
                continue
            slot = (info >> 8) * 16
            if symbols[9] != 16 or slot >= symbols[5] or target in result:
                raise ValueError('ambiguous PLT reference')
            name, = struct.unpack_from('>I', data, symbols[4]+slot)
            result[target] = data[pool[4]+name:data.index(0, pool[4]+name, pool[4]+pool[5])].decode()
    return result


def call_site(block, address):
    # Include only a terminal direct CALL followed by its delay slot.
    # A branch with an annulled slot, an indirect jump or a split block
    # provides insufficient evidence to name a direct destination.
    if len(block) < 8 or len(block) % 4 or address % 4:
        return None
    op, = struct.unpack_from('>I', block, len(block)-8)
    if op >> 30 != 1:
        return None
    site = address + len(block)-8
    return site, (site + (op << 2)) & 0xffffffff


phases=('writer-save','calc-reopen','draw-release')


def system_images(package,plugin,evidence,proof,disk):
    # Use only the stopped disk and UFS extent map sealed with this trace.
    # The final extent is fragment-rounded. Read only ELF section contents.
    verified=profile['prepare'](package,proof,disk,plugin)
    if any(evidence.get(k)!=v for k,v in verified.items()):
        raise ValueError('native image evidence differs from recorded guest')
    images={}
    fixed={'/platform/sun4c/kernel/unix','/usr/openwin/bin/Xsun',
           '/export/home/cde/lib/libXm.so.3','/usr/openwin/lib/libX11.so.4',
           '/usr/openwin/lib/libXt.so.4'}
    fixed.update('/usr/lib/'+name+'.so.1' for name in
                 ('ld','libc','libelf','libm','libkvm','libnsl','libsocket','libthread'))
    fixed.update('/usr/bin/'+name for name in
                 ('vmstat','netstat','iostat','uptime','ps','ls','ksh'))
    reader=runpy.run_path(str(here/'qcow-read251.py'))
    with reader['open_disk'](disk) as source, (proof.parent/'map.tsv').open() as extents:
        for line in extents:
            off,length,pos,name=line.rstrip('\n').split('\t',3)
            if name in fixed or name.startswith(('/usr/openwin/server/lib/',
                                                 '/usr/openwin/server/modules/ddxSUNWcg')):
                data=images.setdefault(name,bytearray())
                if len(data)!=int(pos):
                    raise ValueError(('noncontiguous system image',name))
                data.extend(source[int(off):int(off)+int(length)])
    for name,data in images.items():
        if data[:6]==b'\x7fELF\x01\x02':
            yield name,data


def package_images(package,program):
    for line in (package/'SHA256SUMS').read_text().splitlines():
        checksum,filename = line.split('  ',1)
        elf = package/'tree'/filename
        if filename=='libreoffice/program/libuno_sal.so.3':
            continue
        if elf.parent!=program and filename!='pipewake/libuno_sal.so.3':
            continue
        data = elf.read_bytes()
        if data[:6]!=b'\x7fELF\x01\x02':
            continue
        if sha256(data).hexdigest()!=checksum:
            raise ValueError('changed program file')
        yield elf.name,data


def report(vm, package, plugin, calls=None,phase='writer-save',system=None):
    if phase not in phases:
        raise ValueError('unknown phase')
    program = package/'tree/libreoffice/program'
    evidence = profile['verify'](vm,program/'soffice.bin')
    if (evidence['plugin']!=profile['digest'](plugin) or
            evidence['manifest']!=profile['digest'](package/'SHA256SUMS') or
            (vm/'tags52').read_text().splitlines()!=['1 '+phase] or
            (vm/'phase52').read_bytes()!=bytes([0])):
        raise ValueError('wrong build or profile markers')
    path = vm/'blocks52'
    rows = list(trace['records'](path))
    if not rows or any(mask!=2 or count==0xffffffff for *_,count,mask in rows):
        raise ValueError('require complete, unsaturated single-phase counters')
    whole = sum(r[4] for r in rows)
    print('all guest block entries',whole,flush=True)
    matched = {}
    sites = {}
    def images():
        yield from package_images(package,program)
        if system:
            yield from system_images(package,plugin,evidence,*system)
    for module,data in images():
        # The merged desktop supplies several data-only library stubs.
        # Skip only images that have no executable section at all.
        start, = struct.unpack_from('>I',data,32)
        size,count = struct.unpack_from('>HH',data,46)
        headers = struct.iter_unpack('>10I',data[start:start+size*count])
        if not any(h[2]&4 for h in headers):
            continue
        address,offset,text = trace['code_bytes'](data)
        if len(text)<32768:
            continue
        if module=='soffice.bin':
            bases=[0]
        else:
            try:
                bases=trace['infer_records'](rows,address,text)
            except ValueError as error:
                if str(error)!='insufficient independent matching pages':
                    raise
                continue
        names=functions(data)
        imports = linkage(data) if calls and not module.startswith('/') else {}
        starts=sorted(names)
        for pc,n,_,digest,count,_ in rows:
            for base in bases:
                pos=pc-base-address
                if not 0<=pos<=len(text)-n or trace['fingerprint'](text[pos:pos+n])!=digest:
                    continue
                key=pc,n,digest
                label='(no covering symbol)'
                i=bisect_right(starts,pc-base)-1
                if i>=0 and pc-base+n<=names[starts[i]][0]:
                    label=names[starts[i]][1]
                at_entry = i>=0 and starts[i]==pc-base and label!='(no covering symbol)'
                matched.setdefault(key,set()).add((module,offset+pos,label,at_entry))
                if calls:
                    edge = call_site(text[pos:pos+n], pc-base)
                    if edge:
                        site, dest = edge
                        kind, target = 'unknown', ''
                        if dest in imports:
                            kind, target = 'plt', imports[dest]
                        elif dest in names:
                            kind, target = 'local', names[dest][1]
                        sites[key] = (module, site, label, dest, kind, target)
    if calls:
        totals = Counter()
        for pc,n,_,digest,count,_ in rows:
            key = pc,n,digest
            if key in sites and len(matched[key]) == 1:
                totals[sites[key]] += count
        with calls.open('x', newline='') as out:
            writer = csv.writer(out, delimiter='\t')
            writer.writerow(['block_entries','module','site','caller','destination','kind','target'])
            for (module,site,caller,dest,kind,target),count in totals.most_common():
                writer.writerow([count,module,hex(site),caller,hex(dest),kind,target])
    modules,symbols,blocks,starts_seen=Counter(),Counter(),Counter(),Counter()
    for pc,n,_,digest,count,_ in rows:
        hits=matched.get((pc,n,digest),())
        if len(hits)==1:
            (name,offset,label,at_entry),=hits
            if at_entry:
                starts_seen[name,label]+=count
            modules[name]+=count
            symbols[name,label]+=count
            blocks[name,hex(offset)]+=count
    print('unattributed',whole-sum(modules.values()))
    for kind,table in [('module',modules),('symbol',symbols),('entry',starts_seen),('block',blocks)]:
        for key,count in table.most_common(32):
            print(kind,count,key)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calls', type=Path, help='write direct call block weights by site (TSV)')
    parser.add_argument('--phase',choices=phases,default='writer-save')
    parser.add_argument('--system',type=Path,nargs=2,metavar=('PROOF','STOPPED_DISK'),
                        help='include matching Solaris, CDE and X images from this guest')
    for name in ('vm','package','plugin'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    report(args.vm,args.package,args.plugin,args.calls,args.phase,args.system)
