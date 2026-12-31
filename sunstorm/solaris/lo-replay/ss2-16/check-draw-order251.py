# SPDX-License-Identifier: MPL-2.0
"""Exercise the stacking detector with recorded primitives, without guest credit."""
from pathlib import Path
import runpy
import sys
from PIL import Image,ImageChops

driver=runpy.run_path(str(Path(__file__).with_name('exercise-draw-order251.py')))
folder=Path(sys.argv[1])


def read(name):
    with Image.open(folder/(name+'-after.png')) as frame:
        return frame.convert('RGB').crop(driver['page'])


first=read('line')
plain=Image.new('RGB',first.size,'white')
assert driver['segment'](first,0)
assert not driver['segment'](plain,0)
assert not driver['segment'](read('rectangle'),0)
second=plain.copy()
second.paste(first,(0,45))
lines=ImageChops.darker(first,second)
assert driver['segment'](ImageChops.invert(ImageChops.difference(lines,first)),1)
cover=plain.copy()
cover.paste(read('rectangle'),(-60,-40))


def over(top,bottom):
    mask=ImageChops.difference(top,plain).convert('L').point(lambda p:255 if p else 0)
    return Image.composite(top,bottom,mask)


front=over(cover,lines)
for frame,want in ((front,'front'),(over(second,front),'middle'),
                   (over(lines,cover),'back'),(over(first,front),'reversed lines'),
                   (cover,'changed tail'),(lines,'missing rectangle')):
    actual=driver['stacking'](lines,frame)
    assert actual==want,(actual,want)
print('Draw stacking, reversed strokes, missing cover and missing tails distinguished')
