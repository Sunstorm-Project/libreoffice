# SPDX-License-Identifier: MPL-2.0
"""Match observed advisory spans to the package used by a controlled trial."""
from pathlib import Path
import argparse
import runpy
import struct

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


def verify(tree, vm, exe, modules):
    program = tree/'libreoffice/program'
    expected = span(program/'soffice.bin',True) if exe else 0
    names = policy['providers'] | set(policy['editors'].values())
    sizes = {n:span(program/n,False) for n in sorted(names)} if modules else {}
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
    args = parser.parse_args()
    verify(args.tree,args.capture,args.executable,args.modules)
