# SPDX-License-Identifier: MPL-2.0
"""Join an active-phase-only QEMU trace to the verified Writer installation.

Report block entries, not cycles. The emulator sees all processes.
Only assign symbols with nonzero, covering ELF function ranges.
"""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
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


def report(vm, package, plugin):
    program = package/'tree/libreoffice/program'
    evidence = profile['verify'](vm,program/'soffice.bin')
    if (evidence['plugin']!=profile['digest'](plugin) or
            evidence['manifest']!=profile['digest'](package/'SHA256SUMS') or
            (vm/'tags52').read_text().splitlines()!=['1 writer-save'] or
            (vm/'phase52').read_bytes()!=bytes([0])):
        raise ValueError('wrong build or profile markers')
    path = vm/'blocks52'
    rows = list(trace['records'](path))
    if not rows or any(mask!=2 or count==0xffffffff for *_,count,mask in rows):
        raise ValueError('require complete, unsaturated save-only counters')
    whole = sum(r[4] for r in rows)
    print('all guest block entries',whole,flush=True)
    matched = {}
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
        # The merged desktop supplies several data-only library stubs.
        # Skip only images that have no executable section at all.
        start, = struct.unpack_from('>I',data,32)
        size,count = struct.unpack_from('>HH',data,46)
        headers = struct.iter_unpack('>10I',data[start:start+size*count])
        if not any(h[2]&4 for h in headers):
            continue
        address,offset,text = trace['code'](elf)
        if len(text)<32768:
            continue
        if elf.name=='soffice.bin':
            bases=[0]
        else:
            try:
                bases=trace['infer'](path,address,text)
            except ValueError as error:
                if str(error)!='insufficient independent matching pages':
                    raise
                continue
        names=functions(data)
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
                matched.setdefault(key,set()).add((elf.name,offset+pos,label,at_entry))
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
    for name in ('vm','package','plugin'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    report(args.vm,args.package,args.plugin)
