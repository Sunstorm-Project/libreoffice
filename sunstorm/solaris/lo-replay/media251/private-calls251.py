# SPDX-License-Identifier: MPL-2.0
"""Offline SS2 experiment. Only a complete, isolated package can use these names."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-program251.py'))
desktop = runpy.run_path(str(here/'desktop-names251.py'))
lookup = desktop['lookup']
require = audit['require']
program = Path('libreoffice/program')
core = program/'soffice.bin'


def elf_hash(name):
    return lookup['bucket'](name, 1 << 28)


def shorter(name, taken):
    # Base 16 matches the SysV loader's shift. Adjust for the high bits
    # folded into each step. Only accept an exact result, so even failed
    # probes into other DSOs retain their original bucket and chain order.
    target = elf_hash(name)
    for tag in b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz':
        value = 0
        for _ in range(6):
            key = b'SST'+bytes([tag])+bytes(65+((value >> k) & 15) for k in range(24,-1,-4))
            delta = target-elf_hash(key)
            if not delta:
                if key not in taken:
                    return key
                break
            value = (value+delta) & 0xfffffff
    return name


def inventory(tree, paths, sdk):
    utilities = runpy.run_path(str(here/'service-bindings251.py'))['utilities']
    skip,_ = utilities(tree, tree/program, include_refs=True)
    images = {}
    taken = set()
    exclude = set()
    needed = set()
    users = set()
    candidates = set()
    # Examine every packaged ELF, including executables and the separate SAL.
    for path in sorted(paths):
        data = (tree/path).read_bytes()
        if data.startswith(b'\x7fELF'):
            cls = desktop['probes']['stage']['Executable'] if data[17]==2 else lookup['Elf']
            e = images[path] = cls(data)
            # Standalone tools cannot share the desktop executable lookup scope.
            if path==core or data[17]==3:
                needed.update(audit['Image'](tree/path).needed)
            taken.update(e.names)
            versions = ([1]*len(e.sy) if '.gnu.version' not in e.sec else
                        struct.unpack('>'+str(len(e.sy))+'H', e.bytes('.gnu.version')))
            for n,s,v in zip(e.names,e.sy,versions,strict=True):
                if len(n)<20 or not n.startswith((b'_ZN',b'_ZTh',b'_ZTv')):
                    continue
                # Only strong, unversioned functions. Exclude weak aliases,
                # data, RTTI, mixed providers and non-suite consumers.
                if s[3:5]!=(0x12,0) or v!=1:
                    exclude.add(n)
                elif s[-1] and path==core:
                    candidates.add(n)
                elif (not s[-1] and path.parent==program and path.name not in skip
                      and path.name.endswith('lo.so')):
                    users.add(n)
                else:
                    exclude.add(n)
            start,size = e.ss[4:6]
            data = data[:start]+b'\0'+data[start+size:]
        # Literal lookups do not carry a relocation.
        taken.update(re.findall(rb'SST[A-Za-z][A-P]{7}(?=\0)',data))
        exclude.update(re.findall(rb'_Z(?:N|Th|Tv)[A-Za-z0-9_.$]+(?=\0)', data))
    seen = {p.name for p in images if p.parent==program}
    while needed-seen:
        lib = min(needed-seen)
        require(Path(lib).name==lib, lib)
        path = next((d/lib for d in sdk if (d/lib).is_file()), None)
        require(path, lib)
        native = audit['Image'](path)
        names = {s.encode() for s in native.defs|native.refs|native.weak_refs}
        taken.update(names)
        exclude.update(names)
        needed.update(native.needed)
        seen.add(lib)
    result = {}
    for name in sorted((candidates & users)-exclude):
        key = shorter(name,taken)
        if key!=name:
            require(key not in taken and elf_hash(key)==elf_hash(name), name)
            taken.add(key)
            result[name] = key
    require(result, 'no private calls')
    return images,result


def check_names(images, names):
    known = set().union(*(set(e.names) for e in images.values()))
    require(names.keys()<=known and len(set(names.values()))==len(names)
            and known.isdisjoint(names.values()), 'non-unique private names')
    require(all(re.fullmatch(rb'SST[A-Za-z][A-P]{7}',v) and len(v)<len(n)
                and elf_hash(n)==elf_hash(v) for n,v in names.items()), 'changed loader hash')


def rewrite(e, names):
    # Retain order, suffixes and all offsets used by non-symbol consumers.
    require('.gnu.hash' not in e.sec and '.hash' in e.sec, 'expected SysV lookup')
    pins = e.pinned()
    require(all(e.t[i:e.t.index(0,i)] not in names for i in pins), 'non-symbol user')
    root = lambda pos: e.t.rfind(b'\0',0,pos)+1
    fixed = {root(i) for i in pins}
    uses = defaultdict(list)
    for i,s in enumerate(e.sy):
        uses[root(s[0])].append(i)
    data = bytearray(e.b)
    table = bytearray(len(e.t))
    at = src = 0
    while src<len(e.t):
        end = e.t.index(0,src)+1
        raw = e.t[src:end-1]
        if src in fixed or src not in uses:
            at = src
        key = names.get(raw,raw)
        require(len(key)<=len(raw) and at<=src, 'expanding name')
        table[at:at+len(key)] = key
        for i in uses[src]:
            struct.pack_into('>I',data,e.ds[4]+16*i,at+e.sy[i][0]-src)
        at += len(key)+1
        src = end
    data[e.ss[4]:e.ss[4]+len(table)] = table
    out = type(e)(bytes(data))
    for bucket,indices in out.chains():
        count = out.word(out.sec['.hash'][4])
        require(all(elf_hash(out.names[i])%count==bucket for i in indices), 'wrong hash chain')
    require(out.names==[names.get(n,n) for n in e.names], 'suffix or pinned symbol')
    for i in pins:
        require(out.t[i:out.t.index(0,i)]==e.t[i:e.t.index(0,i)], 'changed dynamic string')
    for i,s in enumerate(e.sy):
        struct.pack_into('>I',data,e.ds[4]+16*i,s[0])
    data[e.ss[4]:e.ss[4]+len(table)] = e.t
    require(data==e.b, 'changed unrelated bytes')
    return out


def replay(before, after, names, trace):
    old,new = before[core],after[core]
    _,phases,_,active = desktop['service_reads'](old,trace)
    def visits(e):
        # Charge every byte of each observed string, on both sides.
        loc = defaultdict(int)
        for i,mask in active.items():
            start = e.sy[i][0]
            for off in range(start,start+len(e.names[i])+1):
                loc[off] |= mask
        return desktop['model']['pages']([(e.ss[3],len(e.t),None,None)],[0],{0:loc},phases)
    a,b = visits(old),visits(new)
    desktop['validate'](a,b)
    for k in a:
        print(k,a[k],b[k])
    for app in lookup['apps']:
        for section in ('.rela.dyn','.rela.plt'):
            stream = list(dict.fromkeys(before[p].names[i>>8] for p in (core,program/app)
                          for _,i,_ in struct.iter_unpack('>III',before[p].bytes(section)) if i>>8))
            for p in (core,program/app):
                ids = list(lookup['walk'](before[p],stream))
                require(ids==list(lookup['walk'](after[p],[names.get(n,n) for n in stream])),
                        'lookup chain changed')
                costs = [(lookup['page_misses'](before[p],ids,c),lookup['page_misses'](after[p],ids,c))
                         for c in (8,32,64,128,256)]
                print(app,section,p.name,costs)
                require(all(y<=x for x,y in costs), 'worse probe locality')


def bindings(images, mapped, names):
    # Verify all consumers, including optional libraries outside editor traces.
    # No symbol index, value, visibility, version or relocation may move.
    exe = images[core]
    other = mapped[core]
    providers = {n:i for i,n in enumerate(exe.names) if n in names}
    require(providers.keys()==names.keys(), 'missing provider')
    before,after = (lookup['probe_table'](e) for e in (exe,other))
    for name,index in providers.items():
        chain = list(before([name]))
        require(chain and chain[-1]==index and chain==list(after([names[name]]))
                and exe.sy[index][-1] and other.sy[index][1:]==exe.sy[index][1:],
                'changed desktop binding')
    used = set()
    count = 0
    for p,e in images.items():
        result = mapped.get(p,e)
        require(result.names==[names.get(n,n) for n in e.names], ('mixed package',p))
        if p==core or p not in mapped:
            continue
        for i,name in enumerate(e.names):
            if name in names:
                require(e.sy[i][1:]==result.sy[i][1:] and not e.sy[i][-1], ('wrong import',p))
                used.add(name)
                count += 1
    require(used==names.keys(),'missing client')
    print(count,'imports verified against',len(used),'desktop functions')


def experiment(stage,trace,*sdk,output=None,expected=None):
    if output is not None:
        require(not output.exists() and not output.is_symlink()
                and not output.resolve().is_relative_to(stage.resolve()), 'use fresh trial directory')
        require(sha256((stage/'SHA256SUMS').read_bytes()).hexdigest()==expected,
                'unverified source manifest')
    files = audit['manifest'](stage)
    tree = stage/'tree'
    audit['check'](tree,sdk)
    images,names = inventory(tree,files,sdk)
    check_names(images,names)
    mapped = {p:rewrite(e,names) for p,e in images.items() if not names.keys().isdisjoint(e.names)}
    print(len(images),'ELFs',len(names),'names',len(mapped),'affected images')
    bindings(images,mapped,names)
    with tempfile.TemporaryDirectory(dir=output.parent if output else None) as scratch:
        package = Path(scratch)/'package'
        trial = package/'tree'
        shutil.copytree(tree,trial)
        for p,e in mapped.items():
            (trial/p).write_bytes(e.b)
            old,new = (audit['Image'](d/p) for d in (tree,trial))
            for attr in ('defs','refs','weak_refs'):
                renamed = {names.get(n.encode(),n.encode()).decode() for n in getattr(old,attr)}
                require(renamed==getattr(new,attr), (p,attr))
            if p in (core,*(program/a for a in lookup['apps'])):
                old_pages = images[p].pages(range(len(e.sy)))
                new_pages = e.pages(range(len(e.sy)))
                require(new_pages<old_pages, ('no reduction in symbol pages',p))
                print(p,old_pages,new_pages)
        audit['check'](trial,sdk)
        replay(images,mapped,names,trace)
        require(files==audit['manifest'](stage), 'source package changed')
        if output is not None:
            hashes = {p:(sha256(mapped[p].b).hexdigest() if p in mapped else digest,mode)
                      for p,(digest,mode) in files.items()}
            manifest = package/'SHA256SUMS'
            manifest.write_text(''.join(f'{digest}  {p}\n' for p,(digest,_) in hashes.items()))
            require(hashes==audit['manifest'](package),'mixed trial files or modes')
            subprocess.run([sys.executable,'-IB',here/'check-launch251.py',trial],check=True)
            print('trial manifest',sha256(manifest.read_bytes()).hexdigest())
            package.rename(output)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=Path)
    parser.add_argument('trace',type=Path)
    parser.add_argument('sdk',type=Path,nargs='+')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--source-sha256')
    args = parser.parse_args()
    if bool(args.output)!=bool(args.source_sha256):
        parser.error('supply both --output and --source-sha256 for an isolated trial')
    experiment(args.stage,args.trace,*args.sdk,output=args.output,expected=args.source_sha256)
