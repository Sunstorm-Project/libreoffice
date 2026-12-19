"""Compare complete package manifests and replay private lookup chains."""
from pathlib import Path
import runpy
import struct
import sys

mod=runpy.run_path(str(Path(__file__).with_name('definition-index251.py')))
ops, Elf, check = mod['ops'], mod['Elf'], mod['check']
core, apps = ops['core'], ops['apps']


def manifest(path):
    return {n:h for h,n in (line.split('  ',1) for line in (path/'SHA256SUMS').read_text().splitlines())}


def corrupt(a,b):
    off,nb,chains=mod['index'](b)
    key,chain=next(iter(chains.items()))
    for pos,value in ((off+8+4*key,0), (off+8+4*(nb+chain[0]),chain[0]),
                      (b.ds[4]+16*chain[0]+4,b.sy[chain[0]][1]^1)):
        bad=bytearray(b.b)
        struct.pack_into('>I',bad,pos,value)
        try:
            mod['verify'](a,Elf(bytes(bad)))
        except ValueError:
            continue
        raise ValueError('accepted corrupt index or symbol')


def report(old,new):
    a,b=manifest(old),manifest(new)
    names=(core,*apps)
    check(a.keys()==b.keys() and {n for n in a if a[n]!=b[n]}==
          {'libreoffice/program/'+n for n in names},'unexpected changes')
    pairs={}
    for name in names:
        before,after=[Elf((root/'tree/libreoffice/program'/name).read_bytes()) for root in (old,new)]
        mod['verify'](before,after)
        corrupt(before,after)
        check(mod['generate'](after)[0].b==after.b,'not idempotent')
        pairs[name]=before,after
    # As in lookup-demand251, model each searched image independently.
    # This cannot establish Solaris loader search order or actual I/O.
    for app in apps:
        stream=ops['requests'](pairs[core][0])+ops['requests'](pairs[app][0])
        for name in (core,app):
            rows=[]
            for image in pairs[name]:
                rows.append([sum(1 for _ in ops['walk'](image,stream))]+
                            [ops['model'](image,stream,c) for c in (32,128,256)])
            print(app,name,'visits and modeled misses',rows)
            check(all(x>=y for x,y in zip(*rows)), 'model regression')


if __name__=='__main__':
    report(*map(Path,sys.argv[1:]))
