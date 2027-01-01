# SPDX-License-Identifier: MPL-2.0
"""Locate the actual 16x16 icon images on the 8-bit CDE desktop.

A match is evidence of presentation only. Reject ambiguous hits for input.
"""
import argparse
import json
from pathlib import Path
import re
from PIL import Image


def assets(icons, app):
    module = {'writer':'swriter','draw':'sdraw','calc':'scalc'}[app]
    bars = json.loads((icons/'toolbar251.json').read_text())[module]
    header = (icons/'toolbar251.hxx').read_text().split(module+'Tools[]={')[1].split('{nullptr')[0]
    rows = re.findall(r'^\{"([^"]+)","[^"]+",[012],(\d+)\},$',header,re.M)
    data = (icons/'icons251.h').read_text().split('bits251[][128]={')[1]
    bits = [bytes(map(int,line[1:-2].split(','))) for line in data.splitlines() if line.startswith('{')]
    commands = [(name, cmd) for name,groups in bars.items() for group in groups for cmd in group]
    for (name,cmd),(actual,index) in zip(commands,rows,strict=True):
        packed = bits[int(index)]
        if len(packed)!=128 or actual!=cmd:
            raise ValueError(('icon inventory mismatch',name,cmd))
        pixels = bytes(value for pair in packed for value in (pair>>4,pair&15))
        side = app=='draw' and name=='toolbar'
        yield f'modules/{module}/toolbar/{name}.xml',cmd,pixels,side


def search(frame, rect):
    left,top,right,bottom = rect
    region = frame.crop(rect).convert('RGB')
    # The fixed SS2 test desktop maps icon grey 6 to the very same X
    # pixel as the toolbar. A transparency mask alone loses those buttons.
    # The flat CDE launchers add Colibre paper to the shared colormap.
    # Select one exact palette for the toolbar. No per-pixel tolerance.
    paper = 0xfafafa if any(c==(250,250,250) for _,c in region.getcolors(256)) else 0xffffff
    palette = [0xaeb2c3,paper,paper,paper,0xff7f7f,0xffdbaa,
               0xaeb2c3,0x3399cc,0xaa6d55,0x444444,0x3f3f3f,0x3f3f3f,
               0x3f3f3f,0x3f3f3f,0xaa2455,0x006699]
    rgb = [c.to_bytes(3,'big') for c in palette]
    stride = 3*region.width
    pixels = region.tobytes()

    def matches(icon):
        pattern = b''.join(rgb[v] for v in icon)
        row = max(range(16),key=lambda i:len(set(icon[16*i:16*i+16])))
        needle = pattern[48*row:48*row+48]
        pos = -1
        while True:
            pos = pixels.find(needle,pos+1)
            if pos<0:
                break
            origin = pos-row*stride
            y,x = divmod(origin,stride)
            if x%3 or x+48>stride or y<0 or y+16>region.height:
                continue
            if all(pixels[origin+i*stride:origin+i*stride+48]==pattern[i*48:i*48+48] for i in range(16)):
                yield left+x//3+8,top+y+8
    return matches


def locate(frame, icons, app):
    if frame.size!=(1152,900):
        raise ValueError('unexpected display geometry')
    inventory=list(assets(icons,app))
    # On the fixed SS2 desktop the side strip starts immediately under
    # the active horizontal bars. Its first tool positively identifies
    # the one-row layout. Never infer hidden controls from missing pixels.
    single=False
    if app=='draw':
        select,=[icon for _,cmd,icon,side in inventory if side and cmd=='.uno:SelectObject']
        single=list(search(frame,(5,82,36,106))(select))==[(20,94)]
    boundary=82 if single else 108
    horizontal = search(frame,(5,55,1147,boundary))
    vertical = search(frame,(5,boundary,65,840)) if app=='draw' else None
    rows=[]
    bars={False:[],True:[]}
    for source,cmd,icon,side in inventory:
        if single and source=='modules/sdraw/toolbar/drawingobjectbar.xml':
            continue
        row=dict(source=source,command=cmd,centers=list((vertical if side else horizontal)(icon)))
        rows.append(row)
        bars[side].append(row)
    for side,bar in bars.items():
        # Repeated images occur in separate Draw toolbars. Resolve them
        # only if the complete visible sequence matches the installed
        # sequence in order, with one physical button per occurrence.
        points={point for row in bar for point in row['centers']}
        ordered=sorted(points,key=lambda p:p if side else p[::-1])
        if len(ordered)==len(bar) and all(pt in row['centers'] for pt,row in zip(ordered,bar)):
            for row,point in zip(bar,ordered):
                row['centers']=[point]
        else:
            # Incomplete frames cannot identify even a lone remaining
            # match when two occurrences compete for the same pixels.
            seen=set()
            shared=set()
            for row in bar:
                shared.update(seen.intersection(row['centers']))
                seen.update(row['centers'])
            for row in bar:
                if shared.intersection(row['centers']):
                    row['centers']=[]
    yield from rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frame',type=Path)
    parser.add_argument('icons',type=Path)
    parser.add_argument('app',choices=('writer','calc','draw'))
    args=parser.parse_args()
    with Image.open(args.frame) as frame:
        for item in locate(frame,args.icons,args.app):
            print(json.dumps(item))
