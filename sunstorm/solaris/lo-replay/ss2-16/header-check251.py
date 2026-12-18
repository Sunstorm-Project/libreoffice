"""SS2 GX Calc comparison for row and column header backgrounds."""
from PIL import Image,ImageChops
from pathlib import Path
import sys
a,b=sys.argv[1:]
for step in ('blank','simple','name1','hint1','result1','name2','hint2','result2','saved'):
    left,right=[Image.open(Path('../ss2-ui64')/(tag+'-'+step+'.png')).convert('RGB') for tag in (a,b)]
    assert left.size==right.size==(1152,900)
    delta=ImageChops.difference(left,right)
    for rect in ((0,0,1152,157),(0,858,1152,900),(41,173,1152,858)):
        assert delta.crop(rect).getbbox() is None,(step,rect,delta.getbbox())
    for name,rect in [('row',(12,290,16,299)),('column',(135,161,149,169))]:
        colors=[img.crop(rect).getcolors() for img in (left,right)]
        print(step,name,colors)
        assert len(colors[0])>1,(step,name,'control did not dither')
        assert colors[1]==[((rect[2]-rect[0])*(rect[3]-rect[1]),(174,178,195))],(step,name,colors)
