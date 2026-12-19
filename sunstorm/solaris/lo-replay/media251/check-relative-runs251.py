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
    # Symbol relocations are identical on both sides and can stay unresolved.
    base = a.sec['.data.rel.ro'][3]
    old = native(a.bytes('.data.rel.ro'))
    initial = native(b.bytes('.data.rel.ro'))
    _, _, pos, length, first = b.unpack('5I', b.sec['.sstrel'][4])
    packed = native(b.b[pos:pos+4*length])
    entries = (word*len(packed)).from_buffer(packed)
    end = base + len(old)*4
    records = []
    for image in (a, b):
        records.append([((addr-base)//4, addend) for addr, info, addend in
                        struct.iter_unpack('>III', image.bytes('.rela.dyn'))
                        if info == 22 and base <= addr < end])
    check(0 <= first-base < len(old)*4, 'bad first address')
    for bias in (0x10000, 0x18000000, 0xe0000000):
        expected, actual = old[:], initial[:]
        for image, relas in zip((expected, actual), records):
            for index, addend in relas:
                image[index] = (bias+addend) & 0xffffffff
        fn((word*len(actual)).from_buffer(actual), bias, entries, length, first-base)
        check(expected == actual, ('C relocation mismatch', bias))


def negative(a, b):
    desc = b.sec['.sstrel'][4]
    _, _, table, count, first = b.unpack('5I', desc)
    data = b.sec['.data.rel.ro']
    for pos, value, reason in (
            (desc+12, count+1, 'invalid table'),
            (table, 0xffffffff, 'unexpected run address'),
            (data[4]+first-data[3], 0, 'incorrect addends')):
        raw = bytearray(b.b)
        struct.pack_into('>I', raw, pos, value)
        try:
            runs['verify'](a, runs['Elf'](bytes(raw)))
        except ValueError as error:
            check(str(error) == reason, str(error))
        else:
            raise ValueError('accepted corrupt table')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)/'runs.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-DSST_HOST_TEST', '-shared', '-fPIC',
                        here/'relative-runs251.c', '-o', lib], check=True)
        fn = ctypes.CDLL(str(lib)).apply_runs251
        fn.argtypes = [ctypes.POINTER(word), word, ctypes.POINTER(word), word, word]
        fn.restype = None
        for name in (ops['core'], *ops['apps']):
            a, b = (ops['read_image'](Path(root), name) for root in sys.argv[1:3])
            runs['verify'](a, b)
            compare(fn, a, b)
            negative(a, b)
            print(name, 'three biases and three corruptions passed')
