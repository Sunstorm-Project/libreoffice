# SPDX-License-Identifier: MPL-2.0
"""Check the actual UTF-8 estimate against UTF-16 lengths on the build host."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

patch = runpy.run_path(str(Path(__file__).with_name('string-capacity251.py')))['patch']
src = patch('ustring', Path(sys.argv[1]).read_text())
start = src.index('static int rtl_ImplGetFastUTF8UnicodeLen(')
code = src[start:src.index('\n}', start)+2]
driver = r"""
#include <iostream>
#include <string>
int main() {
    int len, expected, ascii;
    while (std::cin >> len >> expected >> ascii) {
        if (std::cin.get() != ' ') return 2;
        std::string bytes(len, 0);
        if (!std::cin.read(bytes.data(), len)) return 3;
        bool plain;
        int size = rtl_ImplGetFastUTF8UnicodeLen(bytes.data(), len, &plain);
        if (size != expected || plain != ascii) return 4;
    }
    return std::cin.eof() ? 0 : 5;
}
"""
data = bytearray()


def add(value):
    raw = value.encode('utf8')
    units = len(value.encode('utf-16le')) // 2
    data.extend(f'{len(raw)} {units} {int(value.isascii())} '.encode())
    data.extend(raw)


for start, end in [(0, 0xd800), (0xe000, 0x110000)]:
    for base in range(start, end, 256):
        add(''.join(map(chr, range(base, base+256))))
for value in ['', 'a\0b', 'a𐀀ß😀€', '😀'*17, chr(0x10ffff)]:
    add(value)
files = sorted(Path(sys.argv[2]).glob('acor_*.dat'))
count = 0
for path in files:
    with zipfile.ZipFile(path) as archive:
        if 'DocumentList.xml' in archive.namelist():
            for entry in ET.fromstring(archive.read('DocumentList.xml')):
                for value in entry.attrib.values():
                    add(value)
                    count += 1
if not count:
    raise ValueError('missing AutoCorrect data')
with tempfile.TemporaryDirectory() as directory:
    exe = Path(directory)/'estimate'
    subprocess.run(['c++', '-std=c++17', '-Wall', '-Werror', '-x', 'c++', '-', '-o', exe],
                   input=('using sal_Int32 = int;\n'+code+'\n'+driver).encode(), check=True)
    subprocess.run([exe], input=data, check=True)
print('UTF-16 sizing passed for Unicode scalar batches and', count, 'AutoCorrect values')
