# SPDX-License-Identifier: MPL-2.0
"""Check the exact 64-bit conversion constants in each linked SPARC application."""
from fractions import Fraction
from pathlib import Path
import runpy
import struct
import sys

src, header, old, new = map(Path, sys.argv[1:])
tables = runpy.run_path(str(Path(__file__).resolve().parents[1]/'startup-tables.py'))
original = (src/tables['length_header']).read_text()
edited = header.read_text()
if tables['lengths'](original) != edited:
    raise ValueError('mismatched unit header')
for text in (edited, original.replace('mdBaseLen);', 'other);'), original + '\naLengthMDArray\n'):
    try:
        tables['lengths'](text)
    except ValueError:
        continue
    raise ValueError('unexpected declaration accepted')

# Independent ratios in millimetres, in o3tl::Length order. An element
# holds the reduced numerator. The reverse element supplies its divisor.
inch = Fraction(127, 5)
units = [Fraction(1,100), Fraction(1,10), Fraction(1), Fraction(10),
         Fraction(1000), Fraction(1000000), Fraction(1,36000),
         inch/1440, inch/72, inch/6, inch/1000, inch/100, inch/10, inch,
         inch*12, inch*12*5280, inch/576, inch/96, inch*210/1440, inch*312/1440]
matrix = b''.join(struct.pack('>q', (x/y).numerator) for x in units for y in units)
for name, copies in [('soffice.bin', 14), ('libswlo.so', 2),
                     ('libsclo.so', 2), ('libsdlo.so', 1)]:
    before, after = [(root/name).read_bytes() for root in (old, new)]
    counts = before.count(matrix), after.count(matrix)
    if counts != (copies, 1):
        raise ValueError((name, counts))
    for data in (before, after):
        if b'aLengthMDArray' in data:
            raise ValueError(('unexpected public name or unstripped input', name))
    print(name, *counts, 'copies, file byte change', len(after)-len(before))
