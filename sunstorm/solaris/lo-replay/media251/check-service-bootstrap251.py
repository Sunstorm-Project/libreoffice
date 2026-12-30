# SPDX-License-Identifier: MPL-2.0
"""Check the linked SPARC recipes and distinguish stale or mismatched registries."""
from pathlib import Path
import runpy
import shutil
import struct
import sys
import tempfile

here = Path(__file__).resolve().parent
bank = runpy.run_path(str(here/'service-bank251.py'))
encode = runpy.run_path(str(here/'service-bootstrap251.py'))['encode']


def check(program):
    bank['verify'](program,check_peers=True)
    keys = bank['factory_prefixes'](program, recipes=True)
    locations = bank['origins'](program)[1]
    recipes,limits,special = encode(program,keys,locations)
    if len(special)!=5 or limits[0][1:]!=(32,65,9) or limits[1][1:3]!=(871,1963):
        raise ValueError(('review service inventory',limits))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out/'services').mkdir()
        helper = 'libuno_cppuhelpergcc3.so.3'
        for file in ('services.rdb','services/services.rdb',helper):
            shutil.copyfile(program/file,out/file)
        image = bytearray((out/helper).read_bytes())
        start = image.index(struct.pack('>'+str(len(recipes))+'H',*recipes))
        for offset in (0,64,len(recipes)*2-1):
            pos = start+offset
            image[pos] ^= 1
            (out/helper).write_bytes(image)
            try:
                bank['verify'](out,check_peers=True)
            except ValueError as error:
                if 'bootstrap recipes' not in str(error):
                    raise
            else:
                raise AssertionError('accepted changed constructor recipe')
            image[pos] ^= 1
        (out/helper).write_bytes(image)
        for file in ('services.rdb','services/services.rdb'):
            original = (program/file).read_bytes()
            (out/file).write_bytes(original[:-1]+b' ')
            try:
                encode(out,keys,locations)
            except ValueError as error:
                if 'canonical registry' not in str(error):
                    raise
            else:
                raise AssertionError('accepted unmodeled serialization at build time')
            (out/file).write_bytes(original)
    print(limits, 'verified linked recipes and rejected three damaged rows and two changed inputs')


if __name__=='__main__':
    check(Path(sys.argv[1]))
