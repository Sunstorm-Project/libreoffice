"""Compare resolved SPARC relocation records before and after offline layout."""
import argparse
from pathlib import Path
import runpy
import struct

ops = runpy.run_path(str(Path(__file__).with_name('reloc-order251.py')))
check = ops['check']


def records(elf, section):
    versions = elf.bytes('.gnu.version') if '.gnu.version' in elf.sec else None
    for address, info, addend in struct.iter_unpack('>III', elf.bytes(section)):
        i = info >> 8
        version = versions[2*i:2*i+2] if versions else None
        yield address, info & 255, addend, elf.names[i], elf.sy[i][1:], version


def verify(before, after):
    count, _ = ops['groups'](before)
    check(count == ops['groups'](after)[0], 'relative count changed')
    check(before.sec == after.sec and len(before.b)==len(after.b), 'layout changed')
    check(before.bytes('.dynamic')==after.bytes('.dynamic'), 'dynamic tags changed')
    check(before.bytes('.rela.dyn')[:12*count]==after.bytes('.rela.dyn')[:12*count],
          'relative records changed')
    for section in ('.rela.dyn', '.rela.plt'):
        order = sorted if section == '.rela.dyn' else list
        check(order(records(before,section)) == order(records(after,section)), section)


def negative(elf):
    pos = elf.sec['.rela.dyn'][4]
    start = pos + 12*ops['groups'](elf)[0]
    for offset, value, reason in (
            (pos+4, 0, 'invalid relative prefix'),
            (start, elf.word(pos), 'overlapping or unaligned relocation'),
            (start+4, 3, 'unsupported relocation'),
            (start+8, elf.word(start+8)^1, '.rela.dyn')):
        data = bytearray(elf.b)
        struct.pack_into('>I', data, offset, value)
        try:
            verify(elf, ops['Elf'](bytes(data)))
        except ValueError as exc:
            check(str(exc)==reason, str(exc))
        else:
            raise ValueError('accepted '+reason)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('original', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--include-core', action='store_true')
    args = parser.parse_args()
    names = (('libsofficeapp.so',) if args.include_core else ()) + tuple(ops['apps'])
    for name in names:
        original = ops['read_image'](args.original,name)
        verify(original,ops['read_image'](args.candidate,name))
        negative(original)
        print(name, 'relocation comparison and four negative cases passed')
