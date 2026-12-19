"""Offline Solaris SPARC experiment on private office images only.

Keep the relative prefix and PLT untouched. Move complete runs of ordinary
symbol relocations together. Repack the name and symbol tables through
the existing verified layout pass after choosing the lookup sequence.
"""
import argparse
from collections import OrderedDict
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory

ops = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, check, core, apps = (ops[k] for k in ('Elf','check','core','apps'))
page = 4096


def read_image(src, name):
    elf = Elf((src/name).read_bytes())
    tags = list(struct.iter_unpack('>II', elf.bytes('.dynamic')))
    names = [elf.t[v:elf.t.index(0,v)] for tag,v in tags if tag == 14]
    check(names == [name.encode()], 'wrong suite SONAME')
    for section,tag in (('.hash',4),('.dynstr',5),('.dynsym',6)):
        h = elf.sec[section]
        check(h[2]&2 and h[3]==h[4] and [v for t,v in tags if t==tag]==[h[3]],
              'unexpected lookup table mapping')
    return elf


def groups(elf):
    rela = elf.sec['.rela.dyn']
    tags = dict(struct.iter_unpack('>II', elf.bytes('.dynamic')))
    plt = elf.sec[".rela.plt"]
    count = tags[0x6ffffff9]  # DT_RELACOUNT
    check(all(h[1]==4 and h[2]&2 and h[3]==h[4] and h[9]==12 and
              h[5]%12==0 and h[4]+h[5]<=len(elf.b) for h in (rela,plt)),
          'unexpected relocation section')
    check(tags[20]==7 and tags[11]==16 and rela[9] == tags[9] == 12 and rela[3] == tags[7]
          and rela[3]+rela[5] == tags[23] == plt[3] and plt[5] == tags[2]
          and rela[5]+plt[5] == tags[8] and 0 < count*12 < rela[5], 'unexpected RELA layout')
    check(all((s[3]&15) in (0,1,2,3) for s in elf.sy), 'special symbol type')
    targets = [elf.sec[k] for k in ('.data.rel.ro','.data','.got','.ctors')]
    check(all(h[2]&3==3 for h in targets), 'non-writable relocation section')
    ranges = [h[3:6:2] for h in targets]
    base,size = elf.sec['.plt'][3:6:2]
    seen = set()
    for addr, info, _ in struct.iter_unpack('>III', elf.bytes('.rela.plt')):
        check(info&255 == 21 and addr%4 == 0, 'unexpected PLT relocation')
        slots = range(addr,addr+12,4)
        check(base<=addr and addr+12<=base+size and seen.isdisjoint(slots)
              and 0<info>>8<len(elf.sy), 'invalid PLT entry')
        seen.update(slots)
    runs = {}
    previous = None
    for i,(addr,info,addend) in enumerate(struct.iter_unpack('>III', elf.bytes('.rela.dyn'))):
        check(addr%4 == 0 and addr not in seen, 'overlapping or unaligned relocation')
        seen.add(addr)
        check(any(base <= addr and addr+4 <= base+size for base,size in ranges),
              'unexpected relocation target')
        if i<count:
            check(info == 22, 'invalid relative prefix')
            continue
        index = info>>8
        check(info&255 in (3,20) and 0<index<len(elf.sy), 'unsupported relocation')
        if previous != index:
            check(index not in runs, 'split symbol run')
            runs[index] = []
            previous = index
        runs[index].append((addr,i))
    return count, runs


def repack(elf, prefix, runs, order):
    check(sorted(order)==sorted(runs), 'missing relocation run')
    old = elf.bytes('.rela.dyn')
    permutation = [i for key in order for _,i in runs[key]]
    check(sorted(permutation)==list(range(prefix,len(old)//12)), 'not a permutation')
    pos = elf.sec['.rela.dyn'][4]
    data = bytearray(elf.b)
    for dest,src in enumerate(permutation,prefix):
        data[pos+12*dest:pos+12*(dest+1)] = old[12*src:12*(src+1)]
    out = Elf(bytes(data))
    restored = bytearray(out.b)
    for dest,src in enumerate(permutation,prefix):
        restored[pos+12*src:pos+12*(src+1)] = out.b[pos+12*dest:pos+12*(dest+1)]
    check(restored==elf.b, 'inverse relocation order failed')
    return out


def misses(stream):
    sizes = (32,128,256)
    caches = [OrderedDict() for _ in sizes]
    totals = [0]*len(sizes)
    for key in stream:
        for j,c in enumerate(caches):
            if key in c:
                c.move_to_end(key)
            else:
                totals[j] += 1
                c[key] = None
                if len(c)>sizes[j]:
                    c.popitem(last=False)
    return totals


def targets(runs,order):
    return misses(addr//page for key in order for addr,_ in runs[key])


def access(elf, i):
    yield (elf.ds[4]+16*i)//page
    start=elf.ss[4]+elf.sy[i][0]
    yield from range(start//page,(start+len(elf.names[i]))//page+1)


def load_stream(root, module, chains, buckets):
    # Count the requesting object's record/name, a SysV lookup in the
    # common provider, the source relocation and the actual destination.
    # Applications and core have distinct mappings.
    last = None
    for j,(addr,info,_) in enumerate(struct.iter_unpack('>III', module.bytes('.rela.dyn'))):
        if not info>>8:
            continue
        yield 1,(module.sec['.rela.dyn'][4]+12*j)//page
        key=info>>8
        if last != key:
            last=key
            for p in access(module,key):
                yield 1,p
            name=module.names[key]
            k=ops['bucket'](name,buckets)
            yield 0,(root.sec['.hash'][4]+8+4*k)//page
            for i in chains.get(k,()):
                for p in access(root,i):
                    yield 0,p
                if root.names[i]==name and root.sy[i][-1]:
                    break
                yield 0,(root.sec['.hash'][4]+8+4*(buckets+i))//page
        yield 1,addr//page


def build(src, dest):
    check(not dest.exists() and not dest.is_symlink(), 'output exists')
    root=read_image(src,core)
    chains=dict(root.chains())
    buckets=root.word(root.sec['.hash'][4])
    positions={k:seq[0] for k,seq in chains.items()}
    def model(module):
        return misses(load_stream(root,module,chains,buckets))

    with TemporaryDirectory(dir=dest.parent) as tmp:
        staging=Path(tmp)/'images'
        staging.mkdir()
        for name in apps:
            elf=read_image(src,name)
            prefix,runs=groups(elf)
            before=model(elf)
            old_targets=targets(runs,runs)
            print(name,'original',before,'targets',old_targets,flush=True)
            # Preserve linker order inside each range. Empty provider
            # buckets have no symbol or name page to visit.
            slots={i:positions.get(ops['bucket'](elf.names[i],buckets),len(root.sy))
                   for i in runs}
            best,score=elf,sum(before)
            for width in (512,1024,2048,4096):
                order=sorted(runs,key=lambda i:slots[i]//width)
                image=repack(elf,prefix,runs,order)
                out=ops['arrange'](image,ops['requests'](image))
                after=model(out)
                print(name,width,after,'targets',targets(runs,order),flush=True)
                if sum(after)<score and all(x<=y for x,y in zip(after,before)):
                    best,score=out,sum(after)
            print(name,'selected',model(best),flush=True)
            target=staging/name
            target.write_bytes(best.b)
            target.chmod(0o755)
        staging.rename(dest)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('program',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    build(args.program,args.output)
