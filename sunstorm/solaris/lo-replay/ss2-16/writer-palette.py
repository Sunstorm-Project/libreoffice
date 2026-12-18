"""Check the two margins of the maximized 1152x900 blank Writer fixture."""
from PIL import Image
import sys
im=Image.open(sys.argv[1]).convert('RGB')
assert im.size==(1152,900)
def colors(box):
    return sorted(im.crop(box).getcolors(65536),reverse=True)
count,face=colors((18,52,1040,75))[0]
assert count>20000 and face!=(255,255,255)
assert colors((310,360,800,750))[0][0]>190000 and colors((310,360,800,750))[0][1]==(255,255,255)
sides=[colors((x,250,x+80,750)) for x in (45,950)]
print('menu',face,'workspace', [side[:4] for side in sides])
assert all(side==[(40000,face)] for side in sides), 'workspace differs from CDE menu'
