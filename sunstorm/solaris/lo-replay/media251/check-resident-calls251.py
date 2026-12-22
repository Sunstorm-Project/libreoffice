"""Audit fixed SPARC PLT entries against the matched resident control and GNU as."""
from pathlib import Path
import runpy
import struct
import sys

ops = runpy.run_path(str(Path(__file__).with_name('resident-calls251.py')))
Elf, check = ops['Elf'], ops['check']


def reject(fn, message):
    try:
        fn()
    except ValueError as error:
        check(str(error) == message, error)
    else:
        raise ValueError('invalid image accepted: '+message)


def flip(e, pos):
    b = bytearray(e.b)
    b[pos] ^= 4
    return Elf(bytes(b))


def check_client(name, old, new, targets, blocks):
    original, count = ops['restore'](new, targets)
    check(count and original == old.b and ops['bind'](old, targets) == new.b,
          ('client mismatch', name))
    # Walk the original relocation stream independently of the writer.
    fixed = []
    pending = []
    ph = old.sec['.plt']
    for addr, info, _ in struct.iter_unpack('>III', old.bytes('.rela.plt')):
        i = info >> 8
        pos = ph[4]+addr-ph[3]
        if new.b[pos:pos+12] == old.b[pos:pos+12]:
            pending.append(pos)
            continue
        name_bytes = old.names[i]
        check(name_bytes in targets and old.sy[i][1:] == (0,0,18,0,0)
              and ops['stage']['version'](old,i) == 1, 'unexpected binding')
        address = targets[name_bytes]
        pair = new.b[pos+4:pos+12]
        check(blocks.setdefault(address, pair) == pair, 'inconsistent destination')
        fixed.append((pos,name_bytes))
    check(len(fixed) == count and pending, 'binding coverage')
    off, symbol = fixed[0]
    wrong = dict(targets)
    wrong[symbol] += 4
    reject(lambda: ops['restore'](new, wrong), 'call does not match executable')
    reject(lambda: ops['restore'](flip(new, off+11), targets),
           'call does not match executable')
    reject(lambda: ops['restore'](flip(new, off+8), targets),
           'invalid SPARC call instructions')
    reject(lambda: ops['restore'](flip(new, pending[0]+7), targets),
           'unrelated call changed')
    reject(lambda: ops['bind'](flip(old, off+3), targets), 'invalid PLT index')
    reject(lambda: ops['bind'](flip(old, off+7), targets), 'unexpected unresolved branch')
    reject(lambda: ops['bind'](flip(old, old.sec['.rela.plt'][4]+3), targets),
           'unexpected R_SPARC_JMP_SLOT')
    reject(lambda: ops['bind'](new, targets), 'unexpected unresolved branch')
    print(name, count, 'fixed,', len(pending), 'dynamic')
    return count


def assembly(out, blocks):
    out.mkdir()
    with (out/'calls.s').open('w') as stream, (out/'expected').open('wb') as raw:
        print('.text', file=stream)
        for address, code in sorted(blocks.items()):
            print(f'sethi %hi({address}), %g1\njmpl %g1+%lo({address}), %g0', file=stream)
            raw.write(code)
        # Explicit delay instruction, also at the end of the real PLT.
        print('nop', file=stream)
        raw.write(struct.pack('>I', ops['nop']))


def audit(control, candidate, out, name_order=None, probe_reference=None):
    clients, targets = ops['inventory'](candidate)
    probes = runpy.run_path(str(Path(__file__).with_name('resident-probes251.py')))
    exe = ops['stage']['Executable']((control/'soffice.bin').read_bytes())
    expected = probes['place'](candidate, exe, name_order, probe_reference)
    check(expected.b == (candidate/'soffice.bin').read_bytes(), 'unexpected desktop changes')
    check(ops['inventory'](control) == (clients, targets), 'changed destinations')
    blocks = {}
    total = 0
    for name in clients:
        old, new = [Elf((base/name).read_bytes()) for base in (control, candidate)]
        total += check_client(name, old, new, targets, blocks)
    assembly(out, blocks)
    print(len(clients), 'clients,', total, 'slots,', len(blocks), 'unique destinations')


if __name__ == '__main__':
    audit(*map(Path, sys.argv[1:]))
