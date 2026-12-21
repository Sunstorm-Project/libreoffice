# SPDX-License-Identifier: MPL-2.0
"""Replay the matched 342 desktop lookup profile across the menu relink."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'view-cache-names251.py'))
stage, probes, names, check = (ops[k] for k in ('stage','probes','names','check'))
main = stage['main']


def replay(reference, prior, candidate, order, dest):
    dest.mkdir()
    # Reconstruct the exact fixed-call client set and unpermuted desktop
    # used to generate the previous name order. Never copy call targets.
    with TemporaryDirectory(dir=dest.parent) as tmp:
        old = Path(tmp)
        for p in reference.iterdir():
            if p.is_file() and '.so' in p.name:
                (old/p.name).hardlink_to(p)
        source = stage['Executable']((prior/main).read_bytes())
        before = probes['place'](reference,source)
        (old/main).write_bytes(before.b)
        runs = probes['streams'](old,before)
        check(names['place'](before,runs,order).b == (reference/main).read_bytes(),
              'control no longer matches 342')
        ops['transfer'](old,candidate,order,dest/'names.order')
    for p in candidate.iterdir():
        if p.is_file() and '.so' in p.name:
            (dest/p.name).hardlink_to(p)
    for name,data in probes['calls']['prepare'](candidate):
        (dest/name).unlink()
        (dest/name).write_bytes(data)
    src = stage['Executable']((candidate/main).read_bytes())
    (dest/main).write_bytes(src.b)
    placed = probes['place'](dest,src,dest/'names.order')
    (dest/main).write_bytes(placed.b)
    check(probes['streams'](dest,placed)==runs,'new probe inputs')
    check(probes['place'](dest,src,dest/'names.order',dest).b == placed.b,
          'inconsistent reference replay')


if __name__ == '__main__':
    replay(*map(Path,sys.argv[1:]))
