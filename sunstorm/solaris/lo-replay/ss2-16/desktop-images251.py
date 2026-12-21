"""Select verified SPARC text ranges for desktop-read251.c."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
executed = runpy.run_path(str(here/'executed251.py'))
stage = runpy.run_path(str(here.parent/'media251/resident-stage251.py'))
check = stage['check']
labels = ['soffice.bin','ld.so.1','libsclo.so','libswlo.so','libsdlo.so','libuno_sal.so.3',
          'libconfigmgrlo.so','libstdc++.so.6','libuno_cppu.so.3','libuno_cppuhelpergcc3.so.3',
          'libvclplug_genlo.so']


def regions(exe):
    sec = exe.sec
    def end(name):
        return sec[name][3]+sec[name][5]
    return [(sec['.hash'][3], end('.rela.plt')),
            *[(sec[k][3],end(k)) for k in ('.rodata','.data.rel.ro','.got')]]


def generate(program, loader, blocks):
    exe = stage['Executable']((program/labels[0]).read_bytes())
    print(sha256(exe.b).hexdigest())
    for start, end in regions(exe):
        print(f'{start:x} {end:x}')
    for j, key in enumerate(labels):
        path = (loader if j == 1 else program.parents[1]/'pipewake'/key if j == 5
                else program/key).resolve()
        mask = {2:0x7fe,3:0x7ff800,4:0xff800000}.get(j,0xfffffffe)
        addr, offset, text = executed['code'](path)
        base, = executed['infer'](blocks,addr,text) if j else (0,)
        check(addr+base+len(text) <= 2**32 and len(str(path)) < 1024
              and len(str(path).split()) == 1,'bad SPARC image')
        print(f'{mask:x} {addr+base:x} {offset:x} {len(text):x} {path}',flush=True)


if __name__ == '__main__':
    generate(*map(Path,sys.argv[1:]))
