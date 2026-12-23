# SPDX-License-Identifier: MPL-2.0
"""Compare the visible Draw preview column including CDE's reopen displacement."""
from pathlib import Path
from hashlib import sha256
from PIL import Image, ImageChops
import sys


def check(old, new, phase, maximized=False, historical_reference=False):
    legacy = (5, -23) if phase == 'reopen' else (0, 0)
    current = (-4, -23) if maximized else legacy
    prior = legacy if historical_reference else current

    def pane(vm, dx, dy):
        rect = (43+dx,150+dy,163+dx,857+dy)
        with Image.open(vm/'warm-draw'/('draw-'+phase+'.png')) as im:
            if im.size != (1152,900):
                raise ValueError((phase, im.size))
            return im.crop(rect).convert('RGB')

    a, b = pane(old, *prior), pane(new, *current)
    diff = ImageChops.difference(a,b).getbbox()
    if diff:
        raise ValueError((phase,'changed page strip',diff))
    counts = []
    for page in range(5):
        y = 33+page*147
        width = max(sum(b.getpixel((x,row)) == (0,153,0) for x in range(42,93))
                    for row in range(y-2,y+8))
        if width <= 18:
            raise ValueError((phase,'missing thumbnail content',page+1,width))
        counts.append(width)
    print(phase,sha256(b.tobytes()).hexdigest(),counts)



def roundtrip(folder):
    images = {}
    for step,page in (('first',1),('out8',8),('out16',16),('last',24),
                      ('back16',16),('back8',8),('return',1)):
        with Image.open(folder/(step+'.png')) as image:
            if image.size != (1152,900):
                raise ValueError((step,image.size))
            im = image.convert('RGB')
        # The fixture moves its green rectangle on every page.
        green = (0,153,0)
        top = {1:239,8:410,16:386,24:361}[page]
        rows = [y for y in range(165,845) if im.getpixel((670,y)) == green]
        if not rows or rows[0] != top or rows[-1]-top not in (45,46) or len(rows) < 46:
            raise ValueError((step,'unexpected page position',rows[:2]))
        bars = []
        for y in range(150,870):
            if sum(im.getpixel((x,y)) == green for x in range(85,137)) >= 35:
                if not bars or y-bars[-1][-1] > 10:
                    bars.append([])
                bars[-1].append(y)
        if len(bars) != 5 or any(len(bar)<3 for bar in bars):
            raise ValueError((step,'missing visible preview',bars))
        canvas = im.crop((396,163,928,849))
        if page in images and ImageChops.difference(canvas,images[page]).getbbox():
            raise ValueError((step,'canvas changed on return'))
        images[page] = canvas
        print(step,page,sha256(canvas.tobytes()).hexdigest(),[bar[0] for bar in bars])

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--roundtrip':
        roundtrip(Path(sys.argv[2]))
    else:
        args = sys.argv[1:]
        historical = args[:1] == ['--from-historical']
        maximized = historical or args[:1] == ['--maximized']
        if maximized:
            args = args[1:]
        if len(args) != 2:
            raise SystemExit('[--maximized|--from-historical] OLD NEW or --roundtrip FOLDER')
        for name in ('open','select','home','down','back','save','reopen'):
            check(Path(args[0]), Path(args[1]), name, maximized, historical)
