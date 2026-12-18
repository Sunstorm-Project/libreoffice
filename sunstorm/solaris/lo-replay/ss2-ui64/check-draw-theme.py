"""Check 1:1 captures of the same maximized Draw geometry at 1152 x 900."""
from PIL import Image
import sys
def sample(name):
    im=Image.open(name).convert('RGB')
    assert im.size==(1152,900)
    # CDE offsets subsequent frames by one title bar. Locate the paper
    # using a white horizontal run spanning the interior of the page.
    white=(255,255,255)
    top=next(y for y in range(130,180) if im.crop((300,y,620,y+12)).getcolors()==[(3840,white)])
    assert top in (142,165),top
    def colors(x,y,w,h):
        y+=top-165
        return sorted(im.crop((x,y,x+w,y+h)).getcolors(w*h),reverse=True)
    # Find the paper edge from inside the page. The shadow occupies the
    # first five pixels outside it after resizing via Ctrl+F5.
    left=1+next(x for x in range(270,200,-1) if im.getpixel((x,top+119))!=white)
    assert left in (257,262),left
    return dict(heading=colors(930,149,115,16),panel=colors(930,317,104,10),
                workspace=colors(left-47,230,38,390),paper=colors(300,230,320,100))
before,after=map(sample,sys.argv[1:3])
print('before',before)
print('after',after)
assert len(before['heading'])>1
assert len(after['heading'])==1 and after['heading'][0][1]==after['panel'][0][1]
assert after['paper']==before['paper']==[(32000,(255,255,255))]
assert after['workspace']==[(14820,after['heading'][0][1])]
