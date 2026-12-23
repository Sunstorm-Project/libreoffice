# SPDX-License-Identifier: MPL-2.0
"""Defer XML text storage and size component names for the registry reader."""
from pathlib import Path
import sys


def apply(src, root):
    # Single spans are borrowed. Pad::clear does not write to a zero-length
    # buffer and multi-span or ephemeral text grows through the normal append.
    pad = (src/'include/xmlreader/pad.hxx').read_text()
    field = 'OStringBuffer buffer_{ 256 };'
    if pad.count(field) != 1:
        raise ValueError('review XML pad storage')
    stages = {}
    for stem, method in [('xcsparser', 'handleComponentSchema'),
                         ('xcuparser', 'handleComponentData')]:
        path = root/(stem+'.cxx')
        text = path.read_text()
        start = text.index('::'+method+'(')
        old = 'OStringBuffer buf(256);'
        if text.count(old) != 1 or old not in text[start:text.index("buf.append('.');", start)]:
            raise ValueError('review component identifier construction')
        stages[path] = text.replace(old, 'OStringBuffer buf(48);')
    with (root/'xmlreader/pad.hxx').open('x') as stream:
        stream.write(pad.replace(field, 'OStringBuffer buffer_{ 0 };'))
    for path, text in stages.items():
        path.write_text(text)


if __name__ == '__main__':
    apply(*map(Path, sys.argv[1:]))
