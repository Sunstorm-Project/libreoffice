# SPDX-License-Identifier: MPL-2.0
"""Match observed advisory spans to the package used by a controlled trial."""
from pathlib import Path
import argparse
import runpy
import struct
import re

suite = runpy.run_path(str(Path(__file__).with_name('compare-suite251.py')))
policy, apps = suite['policy'], suite['apps']


def span(path, executable):
    with path.open('rb') as f:
        data = f.read(4096)
    ident, kind, machine, _, _, offset, _, _, size, step, count, *_ = struct.unpack_from('>16sHH5I6H',data)
    if (ident[:6] != b'\x7fELF\x01\x02' or machine != 2 or kind != (2 if executable else 3)
            or size != 52 or step != 32 or offset < size or offset + step*count > len(data)):
        raise ValueError((path,'unexpected ELF layout'))
    loads = [row for row in struct.iter_unpack('>8I', data[offset:offset+step*count]) if row[0]==1]
    first, = [row for row in loads if row[1]==0]
    _,_,base,_,length,memory,flags,_ = first
    if (bool(base) != executable or base % 4096 or flags != 5 or length != memory
            or length < offset+step*count or length > path.stat().st_size
            or any(row[1] and row[2] < base+((length+4095)&~4095) for row in loads)):
        raise ValueError((path,'unexpected executable load'))
    return length


def check_dependencies(program):
    here = Path(__file__).resolve().parent.parent/'media251'
    stage = runpy.run_path(str(here/'resident-stage251.py'))
    exe = stage['Executable']((program/'soffice.bin').read_bytes())
    needed = {exe.t[i:].split(b'\0',1)[0].decode() for tag,i in
              struct.iter_unpack('>II',exe.bytes('.dynamic')) if tag == 1}
    targets = re.findall(r'^\{"([^"]+)", "([^"]+)"\},$', (here/'advice-deps251.inc').read_text(), re.M)
    names = {n for n,_ in targets}
    if names != policy['dependencies'] or len(names) != len(targets) or not names <= needed:
        raise ValueError(('expected direct dependencies', names, needed))
    tree = program.parent.parent
    if 'PIPE251=1' not in (tree/'exercise251.sh').read_text() or (tree/'fixed/libicuuc.so.78').exists():
        raise ValueError('review SS2 library search order')
    sizes = {}
    for name,anchor in targets:
        path = (tree/'pipewake' if name == 'libuno_sal.so.3' else program)/name
        sizes[name] = span(path,False)
        elf = stage['Elf'](path.read_bytes())
        symbols = [sym for key,sym in zip(elf.names, elf.sy) if key == anchor.encode()]
        if len(symbols) != 1 or anchor.encode() in exe.names:
            raise ValueError((name,anchor,'ambiguous dependency anchor'))
        _,addr,_,kind,visibility,section = symbols[0]
        if not (section and kind == 18 and visibility == 0 and 0 < addr < sizes[name]):
            raise ValueError((name,anchor,'expected global code in the first load'))

    return sizes

def verify(tree, vm, exe, modules, dependencies=False):
    program = tree/'libreoffice/program'
    expected = span(program/'soffice.bin',True) if exe else 0
    names = policy['providers'] | set(policy['editors'].values())
    sizes = {n:span(program/n,False) for n in sorted(names)} if modules else {}
    if dependencies:
        sizes.update(check_dependencies(program))
    observed = policy['advice_batch'](vm,apps), policy['module_batch'](vm,apps)
    if observed != (expected,sizes):
        raise ValueError((vm,'wrong advice coverage',observed,expected,sizes))
    print('verified six launches',expected,sizes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--executable', action='store_true')
    parser.add_argument('--modules', action='store_true')
    parser.add_argument('--dependencies', action='store_true')
    args = parser.parse_args()
    verify(args.tree,args.capture,args.executable,args.modules,args.dependencies)
