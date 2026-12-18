"""Check Calc Delete Cells on the 1152 x 900 SS2 CDE lab desktop."""
from pathlib import Path
import runpy,sys
from PIL import Image
base=Path(__file__).resolve().parent.parent
prefix=sys.argv[1]
out=base/'ss2-ui64'
lines=(out/(prefix+'.log')).read_text().splitlines()
assert lines==[s for n in (0,1) for s in ('dialog251 async Motif',f'dialog251 async response={n}')],lines
doc=base/'ss2-ui32'/(prefix+'-strip-calc.ods')
runpy.run_path(str(base/'media251/verify-saved.py'))['verify'](doc.read_bytes(),'.ods')
def selected(tag):
    # Only inspect indicator interiors. The moving focus border is not a mark.
    im=Image.open(out/(prefix+'-'+tag+'.png')).convert('RGB')
    assert im.size==(1152,900)
    centers=[im.crop((454,y-3,461,y+4)) for y in (414,449,484,519)]
    bg=im.getpixel((470,430))
    return [sum(n for n,c in patch.getcolors() if c!=bg)>15 for patch in centers]
for tag,index in [('open',0),('left',1),('repeat',0)]:
    marks=selected(tag)
    print(tag,marks)
    assert marks==[i==index for i in range(4)],'missing or ambiguous selected fill'
