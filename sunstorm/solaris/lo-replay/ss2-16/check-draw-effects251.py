# SPDX-License-Identifier: MPL-2.0
"""Check Draw's visual assertions and exact duplicate toolbar occurrences."""
import json
from pathlib import Path
import runpy
import sys
from PIL import Image,ImageDraw

m=runpy.run_path(str(Path(__file__).with_name('exercise-draw-effects251.py')))
grid=m['grid_state']
shadow=m['shadow_state']
evidence=object.__new__(m['docs']['tools']['Evidence'])
evidence.app='draw'
evidence.entries=list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
controls={evidence.resolve('modules/sdraw/toolbar/'+bar+'.xml','.uno:'+cmd,'native')['control']
          for bar in m['bars'] for cmd in ('GridVisible','FillShadow')}
assert len(controls)==4
assert evidence.resolve('modules/sdraw/menubar/menubar.xml','.uno:AvailableToolbars')['parents']==['.uno:ViewMenu']
bars=m['docs']['shapes']['object_bar_state']
rows=[dict(centers=[(i,68)],source='modules/sdraw/toolbar/' +
           ('drawingobjectbar.xml' if i>=46 else 'standardbar.xml')) for i in range(68)]
assert bars(rows)=='visible' and bars(rows[:46])=='hidden'
assert bars(rows[:-1])=='unexpected'
rows[-1]['centers']=rows[0]['centers']
assert bars(rows)=='ambiguous'
paper=Image.new('RGB',(460,612),'white')
assert grid(paper)=='clear'
dots=paper.copy()
ImageDraw.Draw(dots).point([(x,y) for y in range(8,612,30) for x in range(7,460,30)],'black')
assert grid(dots)=='grid'
# At the SS2 zoom the major intersections are crosses with three minor
# dots per interval. The lattice is rounded to integer screen positions.
crosses=paper.copy()
xs=list(range(21,460,31))
ys=list(range(19,612,31))
offsets=(-15,-7,-1,0,1,8,16)
draw=ImageDraw.Draw(crosses)
for y in ys:
    for x in xs:
        draw.point([(x+d,y) for d in offsets]+[(x,y+d) for d in offsets],'gray')
assert grid(crosses)=='grid'
for x,y,color in [(21,19,'white'),(22,19,'white'),(29,19,'white'),(0,0,'gray')]:
    damaged=crosses.copy()
    ImageDraw.Draw(damaged).point((x,y),color)
    assert grid(damaged)!='grid'
plain=paper.copy()
rect=(100,140,271,276)
ImageDraw.Draw(plain).rectangle(rect,'blue')
assert grid(plain)!='grid'
assert shadow(plain,plain)=='plain'
for dx,dy in [(0,9),(9,0),(9,9),(50,50),(-9,-9)]:
    marked=paper.copy()
    draw=ImageDraw.Draw(marked)
    draw.rectangle((100+dx,140+dy,271+dx,276+dy),'gray')
    draw.rectangle(rect,'blue')
    assert (shadow(plain,marked)=='shadow')==(dx==dy==9)
    draw.rectangle(rect,'red')
    assert shadow(plain,marked)!='shadow'
print('Draw repeated button routes, grid, shadow and incorrect shapes checked')
