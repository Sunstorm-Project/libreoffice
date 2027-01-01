# SPDX-License-Identifier: MPL-2.0
"""Check first and repeat opening of the Writer Font page's native menus."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import time
from PIL import ImageChops

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
tools=docs['tools']
controls={'cbWestStyle':446,'cbWestSize':479,'cbWestLanguage':512}


def locate(frame,name):
    # Match the Western column and all three captions as well as the
    # actual arrow. Do not credit the neighbouring CJK or CTL selectors.
    bounds=tools['character_page_bounds'](frame)
    if not bounds:
        raise ValueError('missing Character frame')
    dx,dy=bounds[0]-21,bounds[1]-177
    y=controls[name]
    for rect,digest in (
            ((39,291,109,314),'910a0808a5774c812753fdd11a8981d2e29deaa67d85aa65201c935487fbaa67'),
            ((39,432,114,526),'35fad7242ece2e0419dae07ccad9c84e00ce3b1624186fb96fba5aa973a91a2d')):
        a,b,c,d=rect
        if sha256(frame.crop((a+dx,b+dy,c+dx,d+dy)).tobytes()).hexdigest()!=digest:
            raise ValueError(('unverified Western selector',name))
    # The arrow follows the expanding field. Search only the Western
    # row, never across the notebook boundary into Asian or Complex.
    y+=dy
    hits=[x for x in range(140+dx,568+dx)
          if sha256(frame.crop((x-8,y-9,x+8,y+9)).tobytes()).hexdigest()==
          'ad74cebccf8aaf4e47d5a9cd343da3d300f887bc60a2362205d112bfb56cc4bd']
    if len(hits)!=1:
        raise ValueError(('expected one Western selector',name,hits))
    return hits[0],y,119+dx


def popup(before,posted,left,y):
    # Look for a new two-pixel raised left edge aligned with the entry,
    # a recessed right edge, and row ink inside that did not exist before.
    light,dark=(220,222,229),(93,96,105)
    pixels=posted.load()
    hits=[]
    for x in range(left-6,left+7):
        start=None
        for row in range(901):
            if row<900 and pixels[x,row]==pixels[x+1,row]==light:
                if start is None:
                    start=row
                continue
            if start is None:
                continue
            top,start=start,None
            if row-top<35 or top>y+20 or row<y-20:
                continue
            mid=(row+top)//2
            for right in range(x+45,1151):
                if pixels[right,mid]!=dark or pixels[right+1,mid]!=dark:
                    continue
                if not all(pixels[right,k]==dark for k in range(top+4,row-4)):
                    continue
                area=(x,top,right+2,min(900,row+2))
                ink=posted.crop(area).convert('L').point(lambda v:255 if not v else 0)
                old=before.crop(area).convert('L').point(lambda v:255 if not v else 0)
                if ImageChops.subtract(ink,old).histogram()[255]>=24:
                    hits.append(area)
                break
    if len(hits)!=1:
        raise ValueError(('expected one populated native choice pane',hits))
    return hits[0]


class FontChoices(docs['Documents']):
    def menu(self,name,cycle):
        case=name+'-'+str(cycle)
        entry=self.evidence.resolve('cui/ui/charnamepage.ui','',name)
        before=self.shot(case+'-before')
        x,y,left=locate(before,name)
        if name=='cbWestLanguage' and x-left<300:
            raise ValueError('Western Language field failed to expand beside Features')
        result='failed'
        expected='opened populated menu and cancelled with original field intact'
        artifacts=[]
        try:
            self.position(x,y)
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',1)
            deadline=time.monotonic()+12
            while True:
                frame=self.shot(case+'-posted')
                try:
                    rect=popup(before,frame,left,y)
                    break
                except ValueError:
                    if time.monotonic()>=deadline:
                        raise
                    time.sleep(.5)
            self.send('sendkey esc',1)
            self.position(8,450)
            restored=self.shot(case+'-restored')
            artifacts.append(case+'-restored.png')
            locate(restored,name)
            if before.crop((left+3,y-8,x-12,y+8)).tobytes()!=restored.crop((left+3,y-8,x-12,y+8)).tobytes():
                raise ValueError('cancel altered field')
            if not ImageChops.difference(frame.crop(rect),restored.crop(rect)).getbbox():
                raise ValueError('menu did not dismiss')
            edge=(rect[0],rect[1]+4,rect[0]+2,rect[3]-5)
            if frame.crop(edge).tobytes()==restored.crop(edge).tobytes():
                raise ValueError('choice pane remains posted')
            result='cancelled'
            observed=expected
        except Exception as error:
            observed=repr(error)
            if not (self.folder/(case+'-posted.png')).exists():
                self.shot(case+'-posted')
            raise
        finally:
            self.evidence.record(entry,case,expected,observed,case+'-before.png',
                                 case+'-posted.png',result,artifacts=artifacts)

    def edit(self):
        def opened(start):
            locate(self.shot('font-western'),'cbWestStyle')
            return 'Western font choices'
        self.font_effects('font','Western font choices',opened,switch_tab=False)
        for cycle in (1,2):
            for name in controls:
                self.menu(name,cycle)
        cancel=self.evidence.resolve('modules/swriter/ui/characterproperties.ui','','cancel')
        bounds=tools['character_page_bounds'](self.shot('font-final'))
        if not bounds:
            raise ValueError('lost Character dialog')
        self.position(bounds[0]+228,bounds[3]-18)
        try:
            self.send('mouse_button 1')
        finally:
            self.send('mouse_button 0',1)
        self.position(157,217)
        self.editor('font-closed')
        self.evidence.record(cancel,'font-cancel','return to Writer','return to Writer',
                             'font-final.png','font-closed.png','cancelled')
        return super().edit()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    desk=FontChoices(args.vm,'writer',args.output)
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,'writer',args.receipt)
        desk.icons=args.icons
        desk.run_document()
