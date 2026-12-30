# SPDX-License-Identifier: MPL-2.0
"""Check big-endian dump trailer handling without guest memory or a disk."""
from pathlib import Path
import runpy
import struct

api = runpy.run_path(str(Path(__file__).with_name('panic-header251.py')))
reason, trailer = api['reason'], api['trailer']


class Disk(bytearray):
    @property
    def size(self):
        return len(self)


disk = Disk(4096 * 8)
disk[508:510] = b'\xda\xbe'
struct.pack_into('>HH', disk, 436, 2, 4)
struct.pack_into('>II', disk, 452, 1, 56)
disk[146:148] = b'\0\3'
before = trailer(disk)
struct.pack_into('>13I', disk, len(disk)-4096, 0x8fca0102,2,3,4096,1,2048,4,7*4096,1,0,64,72,173)
disk[-4032:-4018] = b'Generic\0panic\0'
after = trailer(disk)
assert reason(before,after) == (1,b'panic')


def reject(*args):
    try:
        reason(*args)
    except ValueError:
        return
    raise AssertionError('accepted invalid dump')


reject(after,after)
reject(((0,1),before[1]),after)
for index, value in enumerate((0,1,0,8192,2,0,5,0,0,1000000,12,64,4097)):
    data = bytearray(after[1])
    struct.pack_into('>I',data,index*4,value)
    reject(before,(after[0],data))
data = bytearray(after[1])
data[72:173] = b'x'*101
reject(before,(after[0],data))
print('SS2 dump reason, stale and malformed headers checked')
