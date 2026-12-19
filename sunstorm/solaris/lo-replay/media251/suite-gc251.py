"""Audit --gc-sections after private type localization, before lookup placement."""
from pathlib import Path
import argparse
import runpy
import struct

here = Path(__file__).resolve().parent
contract = runpy.run_path(str(here/'module-private251.py'))['contract']
inspect = runpy.run_path(str(here/'relocation-pages251.py'))['inspect']
libraries = runpy.run_path(str(here/'private-types251.py'))['libraries']


def sections(path):
    with path.open('rb') as stream:
        h = stream.read(52)
        offset, = struct.unpack_from('>I', h, 32)
        size, count, index = struct.unpack_from('>HHH', h, 46)
        if h[:6] != b'\x7fELF\x01\x02' or not offset or size != 40 or not 0 < index < count:
            raise ValueError(path)
        stream.seek(offset)
        headers = list(struct.iter_unpack('>10I', stream.read(count*size)))
        stream.seek(headers[index][4])
        strings = stream.read(headers[index][5])
        return {strings[row[0]:strings.index(0,row[0])].decode(): row[5]
                for row in headers if row[2] & 2}


def compare(before, after):
    deps, old = contract(before)
    other, new = contract(after)
    missing = old-new
    if deps != other or new-old or any(not item[4] for item in missing):
        raise ValueError((before.name, 'dependency or symbol mismatch', new-old,
                          [item for item in missing if not item[4]]))
    first, second = sections(before), sections(after)
    old_target, old_count, *_ = inspect(before)
    new_target, new_count, *_ = inspect(after)
    fields = ['.text', '.rodata', '.data.rel.ro', '.rela.dyn', '.eh_frame', '.eh_frame_hdr']
    return [before.name, sum(missing.values()), before.stat().st_size-after.stat().st_size,
            old_target-new_target, old_count-new_count,
            *(first[k]-second[k] for k in fields)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('control', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    rows = [compare(args.control/name, args.candidate/name) for name in libraries]
    print('library unused_imports file_B target_KiB relocations text_B rodata_B relro_B rela_dyn_B frame_B frame_header_B')
    for row in rows:
        print(*row)
    print('total', *map(sum, zip(*(row[1:] for row in rows))))
