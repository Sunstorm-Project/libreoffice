# SPDX-License-Identifier: MPL-2.0
"""Verify the two numeric cells in historical and maximized SS2 Calc frames."""
from hashlib import sha256
import sys

from PIL import Image


def maximized(image):
    # The active dtwm frame reaches all four corners of the GX screen.
    if image.size != (1152, 900):
        raise ValueError(('unexpected framebuffer size', image.size))
    return all(image.getpixel(point) == (178, 77, 122) for point in
               ((2, 2), (1149, 2), (2, 897), (1149, 897), (160, 2),
                (2, 350), (1149, 350), (150, 897), (800, 897)))


def bitmap(path):
    # Ignore palette noise while retaining the entire digit shapes.
    with Image.open(path) as image:
        return image.convert('L').point(lambda v: 255 if v >= 150 else 0)


def positions(saved, reopened):
    with Image.open(saved) as a, Image.open(reopened) as b:
        frames = (a.convert('RGB'), b.convert('RGB'))
    if any(map(maximized, frames)):
        # Retain the complete RGB digest of the 173 fixture at its new offset.
        for image in frames:
            patch = image.crop((96, 151, 116, 179))
            if not maximized(image) or sha256(patch.tobytes()).hexdigest() != (
                    'e3019623d7c4a75a5b431d66585618801f14b77bec8faae304d83abb631cb59c'):
                raise ValueError('unexpected maximized Calc frame or cell contents')
        return (96, 151), (96, 151)
    expected = bitmap(saved).crop((100, 174, 120, 202))
    if any(part.histogram()[0] <= 10 for part in
           (expected.crop((0, 0, 20, 13)), expected.crop((0, 16, 20, 28)))):
        raise ValueError('missing cell glyphs')
    actual = bitmap(reopened)
    for x, y in [(100, 174), (105, 151)]:
        if actual.crop((x, y, x+20, y+28)).tobytes() == expected.tobytes():
            return (100, 174), (x, y)
    raise ValueError('cell glyphs differ')


def verify(saved, reopened):
    return positions(saved, reopened)[1]


if __name__ == '__main__':
    print('matched cells', verify(*sys.argv[1:]))
