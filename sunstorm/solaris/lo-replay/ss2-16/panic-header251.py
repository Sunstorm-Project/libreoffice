# SPDX-License-Identifier: MPL-2.0
"""Read only the Solaris 2.5.1 SS2 dump trailer of a stopped private guest."""
import argparse
from pathlib import Path
import runpy
import struct

qcow = runpy.run_path(str(Path(__file__).with_name('qcow-read251.py')))
page = 4096


def trailer(disk):
    # Same Sun label and swap tag as ufs-map251. Do not search process data.
    label = disk[0:512]
    if label[508:510] != b'\xda\xbe':
        raise ValueError('not a Sun disk label')
    heads, sectors = struct.unpack_from('>HH', label, 436)
    swaps = [i for i in range(8) if label[142+4*i:144+4*i] == b'\0\3']
    if len(swaps) != 1 or not heads or not sectors:
        raise ValueError('expected one Solaris swap slice')
    cylinder, length = struct.unpack_from('>II', label, 444+8*swaps[0])
    start = cylinder*heads*sectors*512
    end = start + length*512
    if not start or end > disk.size or end-start < page:
        raise ValueError('invalid swap extent')
    return (start,end), disk[end-page:end]


def reason(before, after):
    extent, data = after
    if extent != before[0] or data == before[1]:
        raise ValueError('changed swap layout or no new dump trailer')
    # /usr/include/sys/dumphdr.h, big-endian ILP32. The first copy of the
    # header and the dumped pages can be incomplete after an emulator abort.
    magic, version, flags, block, chunk, bitmap, pages, size, sec, us, ver, msg, limit = \
        struct.unpack_from('>13I', data)
    if (magic != 0x8fca0102 or version != 2 or flags not in (1,3)
            or block != page or chunk != 1 or not 0 < pages <= bitmap*8
            or size != (pages+2+(bitmap+page-1)//page)*page
            or size > extent[1]-extent[0] or not sec or us >= 1000000
            or not 64 <= ver < msg < limit <= page or b'\0' not in data[ver:msg]):
        raise ValueError('not a valid SS2 Solaris 2.5.1 dump trailer')
    text, nul, _ = data[msg:limit].partition(b'\0')
    if not nul or not text:
        raise ValueError('no terminated panic string')
    return sec, text


def read(image):
    info = qcow['query']('info','--output=json',image)
    parent = info.get('full-backing-filename')
    if not parent or not Path(parent).is_absolute():
        raise ValueError('expected a private overlay with a local backing disk')
    with qcow['open_disk'](parent) as base, qcow['open_disk'](image) as disk:
        return reason(trailer(base),trailer(disk))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path)
    sec, text = read(parser.parse_args().overlay)
    print('Solaris dump trailer',sec,repr(text))
