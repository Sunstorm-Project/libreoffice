# SPDX-License-Identifier: MPL-2.0
"""Audit the four linked SPARC constructor lists against the previous binaries."""
from pathlib import Path
from collections import Counter
import runpy
import sys

here = Path(__file__).resolve().parent
streams = runpy.run_path(str(here/'stream-init251.py'))
maps = runpy.run_path(str(here/'xml-enums251.py'))


def sequence(old, new, producers, writer):
    def read(path):
        ctors, dtors, _, _ = streams['tables'](path)
        link = path.with_name(path.name+('.layout' if writer else '.map'))
        owners = streams['owners'](link)
        return [(Path(obj).name, fn) for obj,fn in zip(owners,ctors,strict=True)], dtors

    a, dtors = read(old)
    b, final = read(new)
    count = 1 if writer else 44
    removed = list((Counter(a)-Counter(b)).elements())
    if len(removed) != count or dtors != final or [k for k in a if k not in removed] != b:
        raise ValueError(('unexpected initialization order or cleanup', old, new, removed))
    allowed = {Path(stem).name+'.o' for stem in producers if (stem == maps['writer']) == writer}
    for name, fn in removed:
        if name not in allowed or fn != '_GLOBAL__sub_I_'+name[:-2]+'.cxx':
            raise ValueError(('unrelated initialization', name, fn))
    print(new, len(a), '->', len(b), 'retained in order')
    return set(removed)


def check(src, previous, current, editors, updated):
    producers = maps['producers'](src)
    for writer, before, after, variants in (
            (False, previous, current, ('control/exec','trial/exec')),
            (True, editors, updated, ('raw/sw/libswlo.so','visible/sw/libswlo.so'))):
        x,y = [sequence(before/v,after/v,producers,writer) for v in variants]
        if x != y:
            raise ValueError('different initializer sets')


if __name__ == '__main__':
    check(*map(Path,sys.argv[1:]))
