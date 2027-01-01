# SPDX-License-Identifier: MPL-2.0
"""Exercise both grid and shadow buttons and restore the drawing before save."""
import argparse
from collections import Counter
from pathlib import Path
import runpy
import time
from PIL import Image,ImageChops

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
page=docs['shapes']['page']
bars=('standardbar','drawingobjectbar')


def grid_state(area):
    diff=ImageChops.difference(area,Image.new('RGB',area.size,'white'))
    if not diff.getbbox():
        return 'clear'
    # Require a repeated lattice across most of the page, never a cursor,
    # margin, selection rectangle or thumbnail.
    points=[(x,y) for i,rgb in enumerate(diff.getdata()) if rgb!=(0,0,0)
            for y,x in [divmod(i,area.width)]]
    if len(points)>area.width*area.height//4:
        return 'unexpected fill'
    def axes(axis,length):
        counts=Counter(pt[axis] for pt in points)
        peak=max(counts.values())
        major=sorted(k for k,n in counts.items() if n==peak)
        # The arms of each major cross are not subdivision dots.
        arms={k+d for k in major for d in (-1,1) if 0<=k+d<length} if len(counts)>len(major) else set()
        ticks=sorted(counts.keys()-arms)
        for lines in (major,ticks):
            if len(lines)<6 or lines[-1]-lines[0]<length*.7:
                return None
            gaps=[b-a for a,b in zip(lines,lines[1:])]
            if min(gaps)<3 or max(gaps)-min(gaps)>1:
                return None
        return set(major),set(ticks)|arms
    horizontal=axes(0,area.width)
    vertical=axes(1,area.height)
    if not horizontal or not vertical:
        return 'irregular'
    xs,xticks=horizontal
    ys,yticks=vertical
    expected=len(xs)*len(yticks)+len(ys)*(len(xticks)-len(xs))
    if len(points)!=expected or any(
            not ((x in xs and y in yticks) or (x in xticks and y in ys))
            for x,y in points):
        return 'irregular'
    return 'grid'


def shadow_state(plain,area):
    if area.tobytes()==plain.tobytes():
        return 'plain'
    shape=ImageChops.difference(plain,Image.new('RGB',plain.size,'white')).getbbox()
    if not shape:
        raise ValueError('no reference shape')
    x,y,r,b=shape
    delta=ImageChops.difference(plain,area)
    if delta.crop((x+2,y+2,r-2,b-2)).getbbox():
        return 'changed interior'
    left,top,right,bottom=delta.getbbox()
    if not (left>=x-2 and top>=y-2 and r<right<=r+25 and b<bottom<=b+25):
        return 'unexpected paint bounds'
    def coverage(rect):
        crop=delta.crop(rect)
        return sum(pixel!=(0,0,0) for pixel in crop.getdata())
    if coverage((r,y,right,b))>=b-y-25 and coverage((x,b,r,bottom))>=r-x-25:
        return 'shadow'
    return 'missing edges'


class Drawing(docs['Documents']):
    def observe(self,case,want,detect):
        self.send('sendkey esc',1)
        self.position(157,217)
        deadline=time.monotonic()+12
        consecutive=0
        while True:
            frame=self.editor(case+'-page')
            result=detect(frame.crop(page))
            consecutive=consecutive+1 if result==want else 0
            if consecutive==2:
                return result
            if time.monotonic()>deadline:
                raise ValueError((case,want,result))
            time.sleep(.5)

    def edit(self):
        self.line_and_filling()
        self.blank_paper()
        for state in ('grid','clear'):
            case='standardbar-'+state
            self.exercise('standardbar','.uno:GridVisible',case,state,
                          lambda before:self.observe(case,state,grid_state))
        result=super().edit()
        plain=self.editor('rectangle-plain').crop(page)
        # Verify the separate occurrence on the explicitly enabled bar.
        # Inspect the unobstructed full-width paper below the rectangle
        # after Esc. Clearing the grid must also restore the entire image.
        frame_bottom=525-page[1]
        empty=(0,frame_bottom,plain.width,plain.height)
        if frame_bottom<=0 or grid_state(plain.crop(empty))!='clear':
            raise ValueError('grid measurement area is not empty')
        def below(area):
            status=grid_state(area.crop(empty))
            if status=='clear' and area.tobytes()!=plain.tobytes():
                return 'drawing changed'
            return status
        for state in ('grid','clear'):
            case='drawingobjectbar-'+state
            self.click(625,415)
            self.position(157,217)
            self.exercise('drawingobjectbar','.uno:GridVisible',case,state,
                          lambda before:self.observe(case,state,below))
        for bar in bars:
            for state in ('shadow','plain'):
                case=bar+'-'+state
                self.click(625,415)
                self.position(157,217)
                selected=self.editor(case+'-selected').crop(page)
                box=ImageChops.difference(plain,selected).getbbox()
                if not box or box[2]-box[0]<145 or box[3]-box[1]<110:
                    raise ValueError('missing rectangle selection')
                self.exercise(bar,'.uno:FillShadow',case,state,
                              lambda before:self.observe(case,state,lambda area:shadow_state(plain,area)))
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Drawing(args.vm,'draw',args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.run_document()
