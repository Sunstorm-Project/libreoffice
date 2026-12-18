"""Measure border and toolbar colors on a 1152x900 SS2 Writer framebuffer."""
import sys
from PIL import Image
im=Image.open(sys.argv[1]).convert('RGB')
assert im.size==(1152,900)
def row(y):
    p=im.crop((10,y,1100,y+1))
    colors=p.getcolors(1200)
    return len(colors),sum(n for n,(r,g,b) in colors if max(r,g,b)<80),sum(n for n,(r,g,b) in colors if b>r+35 and b>200)
rows=[row(y) for y in range(45,225)]
def runs(test):
    starts=[]
    for i,r in enumerate(rows):
        if test(r):
            if not starts or starts[-1][-1]!=i+44: starts.append([i+45])
            else: starts[-1].append(i+45)
    return [(run[0],run[-1]) for run in starts]
print('color-rich rows',runs(lambda r:r[0]>=10))
print('dark horizontal edges',runs(lambda r:r[1]>450))
print('blue infobar',runs(lambda r:r[2]>500))
