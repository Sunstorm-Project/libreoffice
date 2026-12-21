# SPDX-License-Identifier: MPL-2.0
"""Keep the matched code attribution map for later guest traces."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
layout = runpy.run_path(str(here/'mapped-order251.py'))['layout']
sections = runpy.run_path(str(here/'block-order251.py'))['sections']


def rows(path):
    data, headers, names = sections(path/'soffice.bin')
    start, offset, size = headers[names.index('.text')][3:6]
    digest = sha256(data[offset:offset+size]).hexdigest()
    return digest, list(layout(path/'exec.map',start,size))


def main(link):
    _, old = rows(link/'control')
    digest, new = rows(link/'trial')
    inputs = {str(link/'inputs'/name) for name in
              ('class_type_info.o','si_class_type_info.o','vmi_class_type_info.o','tinfo.o')}
    if ({r[2] for r in new} - {r[2] for r in old} != inputs or
            [r[1:] for r in old] != [r[1:] for r in new if r[2] not in inputs]):
        raise ValueError('unrelated text change')
    with (link/'trial/class.link').open('w') as out:
        print(digest, '-', file=out)
        for pos, n, obj, _ in new:
            print(f'0x{pos:08x} 0x{n:x} {obj}',file=out)
    print(len(old),len(new),digest)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
