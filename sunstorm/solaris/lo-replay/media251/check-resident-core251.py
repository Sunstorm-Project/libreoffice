"""Audit the complete paired desktop images before building the UFS volume."""
from pathlib import Path
import runpy
import struct
import sys

stage = runpy.run_path(str(Path(__file__).resolve().with_name('resident-stage251.py')))
Elf, check = stage['Elf'], stage['check']


def write_slots(e):
    """Collect non-PLT writes including the existing private relative initializer."""
    slots = set()
    if '.rela.dyn' in e.sec:
        for v,_,_ in struct.iter_unpack('>III',e.bytes('.rela.dyn')):
            check(v % 4 == 0 and v not in slots, 'invalid loader slot')
            slots.add(v)
    if '.sstrel' in e.sec:
        tag,base,table,count,cursor = e.unpack('5I',e.sec['.sstrel'][4])
        check(tag in (0x53535431,0x53535432) and base == e.sec['.sstrel'][3]
              and table+4*count <= e.sec['.rela.dyn'][4], 'bad initializer range')
        lo,size = e.sec['.data.rel.ro'][3:6:2]
        for i in range(count):
            run = e.word(table+4*i)
            cursor += (run >> 16)*4
            for _ in range(run & 65535):
                check(lo <= cursor <= lo+size-4 and cursor not in slots, 'bad run slot')
                slots.add(cursor)
                cursor += 4
    return slots


def writes(e):
    slots = write_slots(e)
    return len(slots), len({v//4096 for v in slots})


def check_client(old, new, addresses):
    pending = {v:(info,a) for v,info,a in struct.iter_unpack('>III',new.bytes('.rela.dyn'))}
    check(len(pending)*12 == new.sec['.rela.dyn'][5], 'duplicate relocated address')
    oldbase, oldpos, size = old.sec['.data.rel.ro'][3:6]
    check(new.sec['.data.rel.ro'] == old.sec['.data.rel.ro'], 'moved tables')
    patched = bytearray(old.bytes('.data.rel.ro'))
    changes = 0
    for v,info,a in struct.iter_unpack('>III',old.bytes('.rela.dyn')):
        if v in pending:
            check(pending.pop(v) == (info,a), 'changed loader reference')
            continue
        i = info >> 8
        check(info & 255 == 3 and a == 0 and old.sy[i][1:] == (0,0,18,0,0)
              and stage['version'](old,i) == 1, 'not a strong ordinary function import')
        check(oldbase <= v and v+4 <= oldbase+size and v % 4 == 0, 'slot outside table')
        offset = v-oldbase
        check(old.word(oldpos+offset) == 0, 'unexpected seed contents')
        struct.pack_into('>I',patched,offset,addresses[old.names[i]])
        changes += 1
    check(not pending and changes and patched == new.bytes('.data.rel.ro'),
          'module does not match executable')
    for key in old.sec.keys()-{'.dynamic','.data.rel.ro','.rela.dyn'}:
        check(old.sec[key] == new.sec[key] and (old.sec[key][1] == 8 or
              old.bytes(key) == new.bytes(key)), ('unrelated section changed',key))
    return changes


def audit(control, candidate):
    stage['verify'](candidate)
    for directory in (control,candidate):
        pair = [writes(cls((directory/name).read_bytes()))
                for name,cls in (('soffice.bin',stage['Executable']),('libsofficeapp.so',Elf))]
        print('desktop writes and target pages', *(sum(col) for col in zip(*pair)))
    exe = stage['Executable']((candidate/'soffice.bin').read_bytes())
    functions = stage['targets'](exe)
    check((control/'services/services.rdb').read_bytes() ==
          (candidate/'services/services.rdb').read_bytes(), 'registry changed')
    calls = runpy.run_path(str(Path(__file__).with_name('resident-calls251.py')))
    clients, targets = calls['inventory'](candidate)
    total = 0
    for name in clients:
        old = Elf((control/name).read_bytes())
        data, count = calls['restore'](Elf((candidate/name).read_bytes()), targets)
        check(count > 0, ('unbound client', name))
        total += count
        if name not in stage['apps']:
            check(old.b == data, ('unrelated client change', name))
            continue
        new = Elf(data)
        print(name, check_client(old,new,functions), 'verified references')
        wrong = {name:address+4 for name,address in functions.items()}
        try:
            check_client(old,new,wrong)
        except ValueError as error:
            if str(error) != 'module does not match executable':
                raise
        else:
            raise ValueError('mismatched executable accepted')
    print(len(clients), 'desktop clients,', total, 'verified direct calls')


if __name__ == '__main__':
    audit(*map(Path,sys.argv[1:]))
