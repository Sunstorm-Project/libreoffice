"""Check the centered Sunstorm SS2 text on the 1152x900 Draw reopen fixture."""
from PIL import Image, ImageChops
import sys

def read(path):
    im = Image.open(path).convert('RGB')
    assert im.size == (1152, 900)
    # Exclude the pointer at (576,450), page edges, rulers and toolbars.
    ink = im.crop((599, 150, 800, 810)).convert('L').point(lambda x: 255 if x < 96 else 0)
    box = ink.getbbox()
    if not box or box[2]-box[0] < 80:
        raise SystemExit(f'{path}: missing text')
    return im, box[1]+150

base, y = read(sys.argv[1])
down, dy = read(sys.argv[2])
up, uy = read(sys.argv[3])
print('text top (px)', y, dy, uy)
print('down change bounds', ImageChops.difference(base, down).getbbox())
if not (dy < y and uy > dy):
    raise SystemExit('FAIL: text did not move up and back down')
