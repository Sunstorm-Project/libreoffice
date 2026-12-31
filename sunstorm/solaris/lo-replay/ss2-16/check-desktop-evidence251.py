# SPDX-License-Identifier: MPL-2.0
"""Replay saved X frames through the action, toolbar and Draw effect recognizers."""
from pathlib import Path
import runpy
import sys
from PIL import Image

here=Path(__file__).resolve().parent
actions=runpy.run_path(str(here/'exercise-cde251.py'))
shapes=runpy.run_path(str(here/'exercise-shapes251.py'))
front=runpy.run_path(str(here/'exercise-front-panel251.py'))
shape=shapes['geometry']
folder=actions['folder']
locate=actions['locate']


def image(path):
    with Image.open(path) as frame:
        return frame.convert('RGB')


def refuse(function,*args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError('accepted ambiguous or incomplete target')


def check_drawer(desk,package,opened):
    positions=front['drawer'](opened,package)
    refuse(front['drawer'],desk,package)
    x,y=front['panel'](opened,package)
    hidden=opened.copy()
    hidden.paste('black',(x-16,y-16,x+16,y+16))
    refuse(front['panel'],hidden,package)
    for app,(x,y) in positions.items():
        # Synthetic frames test recognition only. The real drawer must
        # never count as a minimized window.
        icon=front['desktop_icon']
        refuse(icon,opened,package,app)
        tile=opened.crop((x-16,y-16,x+16,y+16))
        example=opened.copy()
        example.paste(tile,(15,20))
        assert icon(example,package,app)==(31,36)
        refuse(front['drawer'],example,package)
        example.paste(tile,(80,20))
        refuse(icon,example,package,app)
        covered=opened.copy()
        covered.paste('black',(x-16,y-16,x+16,y+16))
        refuse(front['drawer'],covered,package)
    print('Suite button, drawer and minimized icon regions distinguished')


def check(package,icons,launch,writer,calc,draw,opened):
    desk=image(launch)
    positions=folder(desk,package)
    assert len(set(positions.values()))==3
    for x,y in positions.values():
        rect=x-16,y-16,x+16,y+16
        duplicate=desk.copy()
        duplicate.paste(desk.crop(rect),(0,0))
        refuse(folder,duplicate,package)
        covered=desk.copy()
        covered.paste((128,128,128),rect)
        refuse(folder,covered,package)
    print('CDE action artwork, duplicate and obscured action checks passed')
    check_drawer(desk,package,image(opened))
    for app,path,count in [('writer',writer,60),('calc',calc,65),('draw',draw/'rectangle-before.png',68)]:
        frame=image(path)
        refuse(folder,frame,package)
        rows=list(locate(frame,icons,app))
        assert len(rows)==count and all(len(r['centers'])==1 for r in rows),app
        centers=[r['centers'][0] for r in rows]
        assert len(set(centers))==count
        print(app,count,'distinct visible occurrences')
        if app=='draw':
            assert centers[12]==(387,69) and centers[-3]==(613,93)
            for x,y in [centers[12],centers[-3]]:
                missing=frame.copy()
                missing.paste('black',(x-8,y-8,x+8,y+8))
                found=list(locate(missing,icons,app))
                assert not found[12]['centers'] and not found[-3]['centers']
    for name,want in [('blank','empty'),('rectangle-after','rectangle'),
                      ('toolbarUndo1-after','empty'),('toolbarRedo1-after','rectangle'),
                      ('toolbarUndo2-after','empty'),('toolbarRedo2-after','rectangle')]:
        assert shape(image(draw/(name+'.png')),'rectangle')==want,name
    for cmd in ('Undo','Redo'):
        popup=image(draw.parent/'draw-menu4'/('menu'+cmd+'1-menu.png'))
        assert not shapes['disabled'](popup,cmd)
        assert shapes['disabled'](popup,'Undo' if cmd=='Redo' else 'Redo')
    print('Draw shape presence, bounds, removal and disabled history labels checked')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
