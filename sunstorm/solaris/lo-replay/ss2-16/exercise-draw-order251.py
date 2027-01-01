# SPDX-License-Identifier: MPL-2.0
"""Distinguish adjacent and absolute stacking commands on the 8-bit SS2."""
import argparse
from collections import Counter
import io
from pathlib import Path
import runpy
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image,ImageChops

drawing=runpy.run_path(str(Path(__file__).with_name('exercise-draw-effects251.py')))
docs=drawing['docs']
page=drawing['page']
white=(255,255,255)
# Coordinates relative to the tested page crop. The lines start at desk
# (540,350) and (540,395), the rectangle at (480,310). Grid snapping can
# shift endpoints slightly. Measure each actual line before covering it.
bands=((107,170,149,213),(107,215,149,258))
tails=((225,260,280,312),(225,312,280,358))


def segment(area,index):
    crop=area.crop((94,165+45*index,286,320+45*index))
    box=ImageChops.difference(crop,Image.new('RGB',crop.size,'white')).getbbox()
    if not box or not 155<=box[2]-box[0]<=185 or not 120<=box[3]-box[1]<=150:
        return False
    shape=crop.crop(box)
    w,h=shape.size
    points=sum(pixel!=white for pixel in shape.getdata())
    return w*.8<points<w*9 and sum(
        any(shape.getpixel((x,y))!=white for y in range(round(x*(h-1)/(w-1))-3,
                                                         round(x*(h-1)/(w-1))+4))
        for x in range(6,w-6))>=(w-12)*.95


def two_segments(first,area):
    # 749 draw/layers: one pixel on the first stroke changed from
    # (0,102,0) to (51,102,0) at redraw. Require the original footprint
    # and reject loss of ink, moved pixels and any other recolouring.
    if first.size!=area.size or not segment(first,0):
        return False
    changes=0
    for a,b in zip(first.getdata(),area.getdata()):
        if a==white or a==b:
            continue
        changes+=1
        if changes>1 or {a,b}!={(0,102,0),(51,102,0)}:
            return False
    ink=ImageChops.invert(ImageChops.difference(first,area))
    if changes:
        # Exclude the existing stroke from the second line measurement.
        background=Image.new('RGB',first.size,white)
        mask=ImageChops.difference(first,background).convert('L').point(lambda v:255 if v else 0)
        ink.paste(white,(0,0,*first.size),mask)
    return segment(ink,1)


def stroke(area,box):
    return {i for i,pixel in enumerate(area.crop(box).getdata()) if pixel!=white}


def stacking(lines,area):
    # Detect both exposed tails even when the rectangle covers both starts.
    for box in tails:
        expected=stroke(lines,box)
        seen=stroke(area,box)
        if len(expected)<60 or len(expected^seen)>len(expected)*.1:
            return 'changed tail'
    interior=area.crop((58,148,200,250))
    color,count=Counter(interior.getdata()).most_common(1)[0]
    if color==white or count<interior.width*interior.height*.85:
        return 'missing rectangle'
    visible=[]
    for box in bands:
        reference=stroke(lines,box)
        # On the SS2's fixed palette antialiased edge pixels on white
        # can quantize to the green rectangle's fill. Every solid stroke
        # pixel must survive, with no new ink outside the reference.
        solid={i for i,pixel in enumerate(lines.crop(box).getdata()) if pixel==(0,102,0)}
        if len(reference)<60 or len(solid)<45:
            raise ValueError('missing reference stroke')
        pixels=list(area.crop(box).getdata())
        ink={i for i,pixel in enumerate(pixels) if pixel!=color}
        if not ink:
            visible.append(False)
        elif ink<=reference and all(pixels[i]==(0,102,0) for i in solid):
            visible.append(True)
        else:
            return 'damaged stroke'
    return {(False,False):'front',(False,True):'middle',(True,True):'back'}.get(
        tuple(visible),'reversed lines')


def verify_order(data):
    docs['verify']('draw',data)
    ns=docs['ns']
    with ZipFile(io.BytesIO(data)) as archive:
        root=ET.fromstring(archive.read('content.xml'))
    page_node=root.find('office:body/office:drawing/draw:page',ns)
    tags=[node.tag.removeprefix('{'+ns['draw']+'}') for node in page_node]
    if tags!=['line','line','custom-shape']:
        raise ValueError(('wrong saved drawing order',tags))


class Order(drawing['Drawing']):
    def insert(self,name,command,x,y,want,detect):
        def check(before):
            self.drag(x,y,170,136)
            return self.observe(name,want,detect)
        self.exercise('toolbar','.uno:'+command,name,want,check)

    def run(self):
        launch=self.fixture_command()
        self.open_file('initial',launch('saved',initial=True))
        self.line_and_filling()
        self.blank_paper()
        self.insert('first','Line',540,350,'diagonal',
                    lambda area:'diagonal' if segment(area,0) else 'missing')
        first=self.editor('one-line').crop(page)
        def pair(area):
            if two_segments(first,area):
                return 'two diagonals'
            return 'missing or changed line'
        self.insert('second','Line',540,395,'two diagonals',pair)
        lines=self.editor('both-lines').crop(page)
        def order(area):
            return stacking(lines,area)
        self.insert('cover','BasicShapes.rectangle',480,310,'front',order)
        # Start each absolute move two layers away from its destination.
        # Swapping SendToBack with Backward must fail even when there are
        # only three objects on the page.
        for run in (1,2):
            for cmd,want in (('Backward','middle'),('Backward','back'),
                             ('Forward','middle'),('Forward','front'),
                             ('SendToBack','back'),('BringToFront','front')):
                case=cmd+str(run)+'-'+want
                before=self.editor(case+'-plain').crop(page)
                self.click(510,360)
                self.position(157,217)
                selected=self.editor(case+'-selection').crop(page)
                box=ImageChops.difference(before,selected).getbbox()
                if not box or not (30<=box[0]<=55 and 119<=box[1]<=147 and
                                   200<=box[2]<=228 and 256<=box[3]<=286):
                    raise ValueError(('expected rectangle handles',case,box))
                self.exercise('drawingobjectbar','.uno:'+cmd,case,want,
                              lambda before:self.observe(case,want,order))
        self.send('sendkey ctrl-s',12)
        saved=self.close_file('saved')
        verify_order(saved)
        self.open_file('reopen',launch('returned'))
        self.line_and_filling(reopened=True)
        self.observe('restored','front',order)
        if self.close_file('returned')!=saved:
            raise ValueError('saved layers changed on reopen')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Order(args.vm,'draw',args.output)
    with desk.monitor:
        desk.icons=args.icons
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.run()
