# SPDX-License-Identifier: MPL-2.0
"""Keep the basic display pens. Let Cairo populate the indexed cube on demand."""
from pathlib import Path
import sys


def transform(source):
    start = source.index('SalColormap::SalColormap( const SalX11Display*')
    end = source.index('\n}', start)
    body = source[start:end]
    # The private X11 plugin selects the default 8-bit visual. Cairo owns
    # the upload cube and gray ramp. The extra axis ramps have no private
    # pixel consumers, and none of these calls store their return value.
    marker = '    // cube: 6*6*6 - 8 = 208'
    keep, drop = body.split(marker)
    normalized = ''.join(''.join(line.split('//')[0].split()) for line in drop.splitlines())
    expected = ''.join(f'for({c}=0;{c}<0x100;{c}+=0x33)' for c in 'rgb')
    expected += 'GetXPixels(aColor,r,g,b);'
    for c, rgb in [('g','g,g,g'),('g','0,g,0'),('r','r,0,0'),('b','0,0,b')]:
        expected += f'for({c}=0x11;{c}<0xFF;{c}+=0x11)GetXPixels(aColor,{rgb});'
    if (keep.count('    int r, g, b;\n\n') != 1 or keep.count('GetXPixels(') != 12
            or keep.count('GetXPixel(') != 2 or normalized != expected):
        raise ValueError('review X11 colormap initialization')
    keep = keep.replace('    int r, g, b;\n\n','')
    return source[:start]+keep.rstrip()+source[end:]


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(transform(Path(sys.argv[1]).read_text()))
