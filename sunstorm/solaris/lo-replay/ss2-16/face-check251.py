from PIL import Image,ImageChops
from pathlib import Path
import sys
a,b=sys.argv[1:]
for step in ('blank','simple','name1','hint1','result1','name2','hint2','result2','saved'):
    left,right=[Image.open(Path('../ss2-ui64')/(tag+'-'+step+'.png')).convert('RGB') for tag in (a,b)]
    assert left.size==right.size
    delta=ImageChops.difference(left,right)
    print(step,delta.getbbox(),delta.crop((0,180,left.width,left.height)).getbbox())
    if step=='blank':
        for y in range(0,180):
            row=delta.crop((0,y,left.width,y+1))
            if row.getbbox():
                print(y,row.getbbox(),left.getpixel((830,y)),right.getpixel((830,y)))
