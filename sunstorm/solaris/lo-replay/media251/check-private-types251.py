"""Compare the SPARC loader and section views, then exercise sectionless inventory."""
from pathlib import Path
import argparse
import runpy
import struct
import tempfile

here = Path(__file__).resolve().parent
reader = runpy.run_path(str(here/'private-data251.py'))
types = runpy.run_path(str(here/'private-types251.py'))
symbols = reader['symbols']


def check(path, temp):
    with path.open('rb') as stream:
        header = stream.read(52)
        if header[:6] != b'\x7fELF\x01\x02':
            raise ValueError(path)
        strings, table = reader['dynamic_tables'](stream, header)
    expected = [(strings[p:strings.index(0, p)].decode(), info, vis, idx)
                for p,_,_,info,vis,idx in struct.iter_unpack('>IIIBBH', table)
                if strings[p:p+2] == b'_Z']
    if not expected or list(symbols(path)) != expected:
        raise ValueError(('section and loader inventories disagree', path))
    image = bytearray(path.read_bytes())
    image[32:36] = bytes(4)
    image[46:52] = bytes(6)
    stripped = temp/path.name
    stripped.write_bytes(image)
    if list(symbols(stripped)) != expected:
        raise ValueError(('lost symbols without section headers', path))
    print(path.name, len(expected))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--weak-functions', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in (*types['libraries'], 'libswuilo.so', 'libconfigmgrlo.so'):
            check(args.root/'libreoffice/program'/name, folder)
        fresh = folder/'plan'
        types['inventory'](args.root, fresh, args.weak_functions)
        for file in fresh.iterdir():
            if file.read_bytes() != (args.plan/file.name).read_bytes():
                raise ValueError(('stale inventory', file.name))


if __name__ == '__main__':
    main()
