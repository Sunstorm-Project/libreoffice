"""Compare digit shapes on the same Solaris guest before and after reopen."""
from PIL import Image
from pathlib import Path
import sys
def cells(path,dx=0,dy=0):
    im=Image.open(path).convert('L')
    assert im.size==(1152,900)
    return [im.crop((104+dx,y+dy,122+dx,y+dy+12)).point(lambda p:255 if p<128 else 0) for y in (174,190)]
ref=cells('calc-formula.png')
assert all(p.getbbox() for p in ref)
assert ref[0].tobytes()!=ref[1].tobytes()
for path in sys.argv[1:]:
    im=Image.open(path).convert("L").point(lambda p:255 if p<128 else 0)
    matches=[(dx,dy) for dx in range(-12,13) for dy in range(-32,33)
             if all(im.crop((104+dx,y+dy,122+dx,y+dy+12)).tobytes()==r.tobytes()
                    for y,r in zip((174,190),ref))]
    assert len(matches)==1,(path,matches)
    print(Path(path).name,'both displayed values match at window offset',matches[0])
