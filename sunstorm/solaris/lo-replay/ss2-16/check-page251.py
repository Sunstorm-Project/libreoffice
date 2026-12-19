"""Verify keyboard focus in the 1152x900 SS2 Writer Go to Page fixture."""
import sys
from pathlib import Path
from PIL import Image, ImageChops

root = Path(sys.argv[1])
def capture(suffix):
    with Image.open(root/('page-'+suffix+'.png')) as source:
        if source.size != (1152,900):
            raise ValueError('unexpected screen size')
        return source.convert('RGB')

selected = capture('selected')
caret = capture('caret')
typed = capture('typed')
actions = (482,485,660,515)

def changed(a,b,box):
    return ImageChops.difference(a.crop(box), b.crop(box)).getbbox() is not None

if changed(selected,caret,actions) or changed(selected,typed,actions):
    raise ValueError('button focus changed during page number entry')
# On Solaris Motif Right at the end may retain the selection.
# Check the actual digit, independent of the cursor at its right edge.
empty = capture('empty')
if changed(selected,empty,actions):
    raise ValueError('button focus changed during deletion')
def ink(image):
    return {(x,y) for y in range(441,454) for x in range(540,545)
            if sum(image.getpixel((x,y))) < 350}
pixels = {(x,y) for y in range(441,454) for x in range(540,545)}
digit = {(542,y) for y in range(443,452)} | {(541,444),(540,445)}
if ink(selected) != pixels - digit:
    raise ValueError('expected the initially selected digit 1')
if ink(empty) or ink(typed) != digit:
    raise ValueError('Backspace and typing did not clear and restore the digit 1')
