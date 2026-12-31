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
paper=Image.new('RGB',(460,612),'white')
assert grid(paper)=='clear'
dots=paper.copy()
ImageDraw.Draw(dots).point([(x,y) for y in range(8,612,30) for x in range(7,460,30)],'black')
assert grid(dots)=='grid'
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
