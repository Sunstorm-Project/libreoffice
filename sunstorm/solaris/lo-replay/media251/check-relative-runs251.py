"""Exercise the production C loop on real table words in host byte order."""
from array import array
import ctypes
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
runs = runpy.run_path(str(here/'relative-runs251.py'))
ops, check = runs['ops'], runs['check']
word = ctypes.c_uint32


def native(data):
    result = array('I')
    result.frombytes(data)
    check(result.itemsize == 4, 'host word width')
    if sys.byteorder == 'little':
        result.byteswap()
    return result


def compare(fn, a, b):
    # Compare the entire data section, including holes, at multiple biases.
    # Assign deterministic addresses by symbol index. Include weak symbols
    # resolving to zero, high addresses and wraparound in the sum.
    base = a.sec['.data.rel.ro'][3]
    old = native(a.bytes('.data.rel.ro'))
    initial = native(b.bytes('.data.rel.ro'))
    _, _, pos, length, first = b.unpack('5I', b.sec['.sstrel'][4])
    packed = native(b.b[pos:pos+4*length])
    entries = (word*len(packed)).from_buffer(packed)
    end = base + len(old)*4
    records = []
    for image in (a, b):
        records.append([((addr-base)//4, info, addend) for addr, info, addend in
                        struct.iter_unpack('>III', image.bytes('.rela.dyn'))
                        if base <= addr < end])
    check(0 <= first-base < len(old)*4, 'bad first address')
    for bias in (0x10000, 0x18000000, 0xe0000000):
        expected, actual = old[:], initial[:]
        for image, relas in zip((expected, actual), records):
            for index, info, addend in relas:
                if info == 22:
                    symbol = bias
                else:
                    check(info & 255 in (3, 20), 'unexpected data relocation')
                    symbol = ((info >> 8)*0x9e3779b1 + bias) & 0xffffffff
                    if bias == 0x10000 and a.sy[info >> 8][3] >> 4 == 2:
                        symbol = 0
                image[index] = (symbol+addend) & 0xffffffff
        fn((word*len(actual)).from_buffer(actual), bias, entries, length, first-base)
        check(expected == actual, ('C relocation mismatch', bias))


def negative(a, b):
    desc = b.sec['.sstrel'][4]
    _, _, table, count, first = b.unpack('5I', desc)
    data = b.sec['.data.rel.ro']
    cases = [
        (desc+12, count+1, 'invalid table'),
        (table, 0xffffffff, 'unexpected run address'),
        (data[4]+first-data[3], b.word(data[4]+first-data[3]) ^ 4, 'incorrect addends')]
    if b.word(desc) == runs['repeat_magic']:
        live = {addr: (info, add) for addr, info, add in
                struct.iter_unpack('>III', b.bytes('.rela.dyn'))}
        copies = 0
        for addr, info, add in struct.iter_unpack('>III', a.bytes('.rela.dyn')):
            if info & 255 != 3 or addr in live:
                continue
            pos = data[4]+addr-data[3]
            code = b.word(pos)
            source = addr - (code & 0x7fffffff)
            check(code >> 31 and 0 < addr-source < 65536 and
                  live.get(source) == (info, add), 'bad loader source')
            if not copies:
                cases.append((pos, 0x80000000, 'incorrect addends'))
            copies += 1
        check(copies, 'missing copies')
        print(copies, 'loader sources checked')
    for pos, value, reason in cases:
        raw = bytearray(b.b)
        struct.pack_into('>I', raw, pos, value)
        try:
            runs['verify'](a, runs['Elf'](bytes(raw)))
        except ValueError as error:
            check(str(error) == reason, str(error))
        else:
            raise ValueError('accepted corrupt table')


def installed(packed, final):
    # Later packaging may renumber symbols. Compare actual relocation
    # identities, including the addend, instead of raw symbol indexes.
    for key in ('.init', '.text', '.data.rel.ro', '.sstrel'):
        check(packed.bytes(key) == final.bytes(key), key)
    _, _, table, count, _ = packed.unpack('5I', packed.sec['.sstrel'][4])
    check(packed.b[table:table+4*count] == final.b[table:table+4*count], 'run table')
    def identities(image):
        for addr, info, add in struct.iter_unpack('>III', image.bytes('.rela.dyn')):
            i = info >> 8
            yield addr, info & 255, image.names[i], image.sy[i][1:], add
    check(list(identities(packed)) == list(identities(final)), 'final relocations')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)/'runs.so'
        first = ops['read_image'](Path(sys.argv[1]), ops['core'])
        tag = first.word(first.sec['.sstrel'][4])
        flags = ['-DSST251_REPEAT_WORDS'] if tag == runs['repeat_magic'] else []
        subprocess.run(['cc', *flags, '-std=c11', '-O2', '-DSST_HOST_TEST', '-shared', '-fPIC',
                        here/'relative-runs251.c', '-o', lib], check=True)
        fn = ctypes.CDLL(str(lib)).apply_runs251
        fn.argtypes = [ctypes.POINTER(word), word, ctypes.POINTER(word), word, word]
        fn.restype = None
        for name in (ops['core'], *ops['apps']):
            a, b = (ops['read_image'](Path(root), name) for root in sys.argv[1:3])
            check(a.word(a.sec['.sstrel'][4]) == tag, 'mixed initializer versions')
            runs['verify'](a, b)
            compare(fn, a, b)
            negative(a, b)
            if len(sys.argv) == 4:
                installed(b, ops['read_image'](Path(sys.argv[3]), name))
            print(name, 'three biases and corruption checks passed')
