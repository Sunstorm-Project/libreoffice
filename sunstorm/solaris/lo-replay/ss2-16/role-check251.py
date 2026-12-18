"""Compare Calc content separately from the CDE-coloured headers on SS2 GX."""
from PIL import Image,ImageChops
from pathlib import Path
import sys
a,b=sys.argv[1:]
for step in ('blank','simple','name1','hint1','result1','name2','hint2','result2','saved'):
    left,right=[Image.open(Path('../ss2-ui64')/(tag+'-'+step+'.png')).convert('RGB') for tag in (a,b)]
    assert left.size==right.size==(1152,900)
    delta=ImageChops.difference(left,right)
    # Includes all visible data cells, selection and function popup.
    rect=(41,173,1117,857)
    box=delta.crop(rect).getbbox()
    print(step,box)
    assert box is None
