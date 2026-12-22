# SPDX-License-Identifier: MPL-2.0
"""Place separately compiled graphics functions using the matching SS2 control."""
from pathlib import Path
import re
import runpy
import sys

root = Path(__file__).resolve().parent.parent
layout = runpy.run_path(str(root/'code-layout251.py'))
blocks, functions = layout['blocks'], layout['functions']


profiles = {'font': (692, 602), 'cairo': (680, 680), 'pixman': (101, 101)}


def train(control, trace):
    # Keep only phase membership for named functions. The normal build
    # needs neither a guest nor the original execution trace.
    weights = blocks['weights'](control, trace)
    if not weights:
        raise ValueError('missing profile')
    with trace.open() as stream:
        print(stream.readline().strip())
    for name, (mask, _) in sorted(weights.items()):
        print(name, hex(mask))


def profile(work, lib):
    path = Path(__file__).with_name(lib+'-phases251.list')
    header, *rows = path.read_text().splitlines()
    reference = {name for name, _, _ in blocks['functions'](work/'control/linked', header.split())}
    weights = {}
    for row in rows:
        name, bits = row.split()
        mask = int(bits, 16)
        if (name not in reference or name in weights or not mask or mask & ~0xfffffffe
                or not re.fullmatch(r'[a-zA-Z0-9_.$]+', name)):
            raise ValueError(row)
        weights[name] = mask
    trial = functions(work/'trial/linked')
    selected = {name: mask for name, mask in weights.items() if name in trial}
    if (len(weights), len(selected)) != profiles[lib]:
        raise ValueError(('review graphics profile', len(weights), len(selected)))
    return trial, selected


def order(work, lib='font'):
    trial, weights = profile(work, lib)
    layout['order'](work/'order.ld', trial, weights)


def compare(work, lib='font'):
    _, selected = profile(work, lib)
    counts = layout['compare'](work/'trial/linked', work/'sectioned/linked', work/'ordered/linked',
                               selected)
    print('phase pages', counts)
    print('sum of phases', *map(sum, zip(*counts[:-1])))
    print('all phases', *counts[-1])


if __name__ == '__main__':
    if sys.argv[1] == 'train':
        train(*map(Path, sys.argv[2:]))
    else:
        {'order': order, 'compare': compare}[sys.argv[1]](Path(sys.argv[2]), *sys.argv[3:])
