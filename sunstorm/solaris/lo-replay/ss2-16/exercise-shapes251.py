# SPDX-License-Identifier: MPL-2.0
"""Draw geometry and clipboard regressions in a disposable blank SS2 editor."""
import argparse
import json
from hashlib import sha256
import time
from pathlib import Path
import runpy
from PIL import ImageChops, Image

here=Path(__file__).resolve().parent
tools=runpy.run_path(str(here/'exercise-toolbar251.py'))
# Inside the blank page, away from the page margins and workspace controls.
page=(436,177,896,789)


def rectangle_selection(before,after):
    # The selection must add eight small handles around the same shape.
    if geometry(before,'rectangle')!='rectangle':
        raise ValueError('no initial rectangle')
    base=before.crop(page)
    box=ImageChops.difference(base,Image.new('RGB',base.size,'white')).getbbox()
    left,top,right,bottom=box
    changed=ImageChops.difference(base,after.crop(page))
    for i,x in enumerate((left,(left+right)//2,right-1)):
        for j,y in enumerate((top,(top+bottom)//2,bottom-1)):
            if i==j==1:
                continue
            tile=(x-7,y-7,x+8,y+8)
            if sum(1 for rgb in changed.crop(tile).getdata() if any(rgb))<25:
                raise ValueError(('missing selection handle',i,j))
            changed.paste((0,0,0),tile)
    if changed.getbbox():
        raise ValueError('rectangle changed outside the handles')
    return 'eight selection handles'


def geometry(frame, kind):
    crop=frame.crop(page)
    delta=ImageChops.difference(crop,Image.new('RGB',crop.size,'white'))
    box=delta.getbbox()
    if not box:
        return 'empty'
    shape=crop.crop(box)
    w,h=shape.size
    if not (155<=w<=185 and 120<=h<=150):
        return f'unexpected bounds {box}'
    def ink(x,y):
        return shape.getpixel((int(w*x),int(h*y)))!=(255,255,255)
    # Reject a rectangle in place of an ellipse or a diagonal. A thumbnail,
    # status message or change to the selection handles cannot satisfy this.
    corners=[ink(x,y) for x in (.08,.92) for y in (.08,.92)]
    middle=[ink(x,y) for x,y in ((.5,.5),(.2,.5),(.8,.5),(.5,.2),(.5,.8))]
    if kind=='line':
        count=0
        for x in range(5,w-5):
            y=round(x*(h-1)/(w-1))
            if any(shape.getpixel((x,j))!=(255,255,255) for j in range(y-3,y+4)):
                count+=1
        if count>=(w-10)*.95 and sum(middle)<=1 and not corners[1] and not corners[2]:
            return 'line'
    elif all(middle):
        if all(corners):
            return 'rectangle'
        if not any(corners):
            return 'ellipse'
    return 'unrecognized geometry'


# Disabled labels sampled from 715 Draw before and after undoing the
# sole shape. Only the stable command prefix is included, never its suffix.
disabled_labels={
    'Undo':(64,'429bd251a1b3c696dcf669571f2849b694fa1c4162ce2b781085be9d208883dc'),
    'Redo':(85,'58253e808934e58b4f708c2b0ef51f4b0bb3ba9eb8a60e398a896a4bcadcae94'),
}


def disabled(frame,cmd):
    y,expected=disabled_labels[cmd]
    # The current Motif pulldown starts one pixel above and left of 715.
    # Require the same entire embossed label at exactly one known origin.
    return sum(sha256(frame.crop((68+d,y-8+d,103+d,y+9+d)).tobytes()).hexdigest()==expected
               for d in (0,-1))==1


def toolbar_menu_point(frame,rect,caption):
    # Full enabled caption masks from 751. The two-pixel raised Motif
    # edge anchors each search, without assuming a fixed row number.
    masks={
        'Toolbars':(18,31,'d7b20199eeca98168f0ad7c4c66440eab867029345ae226c7d6c3bbded4fb2a4'),
        'Line and Filling':(19,54,'d2968d7d17ed38ffd105a1c3c6c9efdd81379e44d50383358e6691677e863126')}
    offset,center,digest=masks[caption]
    left,top,right,bottom=rect
    if frame.size!=(1152,900) or not (0<left<right<=1152 and 0<=top<bottom<=900):
        raise ValueError('invalid toolbar pane bounds')
    hits=[]
    pixels=frame.load()
    edge=(220,222,229)
    ink=frame.convert('L').point(lambda p:255 if p==0 else 0)
    for x in range(left,right-offset-141):
        # A real pane edge spans several rows. Exclude the light header
        # and the borders of individual controls on the underlying page.
        start=None
        for y in range(top,bottom+1):
            if y<bottom and pixels[x,y]==edge and pixels[x+1,y]==edge:
                if start is None:
                    start=y
                continue
            if start is None:
                continue
            first,start=start,None
            if y-first<42:
                continue
            column=ink.crop((x+offset,first,x+offset+142,y)).tobytes()
            for pos in range(y-first-19):
                if sha256(column[pos*142:(pos+20)*142]).hexdigest()==digest:
                    hits.append((x+offset+center,first+pos+10))
    if len(hits)!=1:
        raise ValueError(('missing or ambiguous Draw toolbar caption',caption,hits))
    return hits[0]


def object_bar_state(rows):
    # Do not choose one of several identical images on a partial frame.
    if any(len(r['centers'])!=1 for r in rows):
        return 'incomplete'
    points={tuple(r['centers'][0]) for r in rows}
    if len(points)!=len(rows):
        return 'ambiguous'
    count=sum(r['source']=='modules/sdraw/toolbar/drawingobjectbar.xml' for r in rows)
    if (len(rows),count)==(46,0):
        return 'hidden'
    if (len(rows),count)==(68,22):
        return 'visible'
    return 'unexpected'


class CanvasToolbar(tools['Toolbar']):
    def line_and_filling(self,*,reopened=False):
        # The private reopen starts a fresh process. A missing toolbar
        # changes Fit Page zoom, so restore it before comparing pixels.
        prefix='reopen-' if reopened else ''
        # DrawWindowState ships Line and Filling with Visible=false.
        # Use the supported View command on the private test desktop.
        # Never substitute a similarly named tool on another bar.
        initial,rows=self.scan(prefix+'bars-initial')
        state=object_bar_state(rows)
        if state=='visible':
            return
        if state!='hidden' or self.app!='draw':
            raise ValueError(('unverified Draw toolbar layout',state))
        source='modules/sdraw/menubar/menubar.xml'
        entry=self.evidence.resolve(source,'.uno:AvailableToolbars')
        if entry['parents']!=['.uno:ViewMenu']:
            raise ValueError('unexpected Toolbars parent')
        def pane(name,rect,caption):
            deadline=time.monotonic()+18
            while True:
                frame=self.shot(name)
                try:
                    return toolbar_menu_point(frame,rect,caption)
                except ValueError:
                    if time.monotonic()>deadline:
                        raise
                    time.sleep(.35)
        def move(dx,dy):
            while dx or dy:
                x,y=(max(-55,min(55,v)) for v in (dx,dy))
                self.send(f'mouse_move {x} {y}')
                dx-=x
                dy-=y
        result='blocked'
        actual='View not opened'
        artifacts=[]
        try:
            if tools['words'](initial,(5,29,700,52)).split()[:4]!=['File','Edit','View','Insert']:
                raise ValueError('Draw View heading missing')
            self.position(117,41)
            self.send('mouse_button 1')
            try:
                x,y=pane(prefix+'bars-view',(91,55,270,320),'Toolbars')
                artifacts.append(prefix+'bars-view.png')
                move(x-117,y-41)
                tx,ty=pane(prefix+'bars-menu',(x+75,55,750,862),'Line and Filling')
                artifacts.append(prefix+'bars-menu.png')
                result='failed'
                move(tx-x,0)
                move(0,ty-y)
                self.shot(prefix+'bars-target')
                artifacts.append(prefix+'bars-target.png')
            finally:
                self.send('mouse_button 0',1)
            deadline=time.monotonic()+20
            while True:
                _,rows=self.scan(prefix+'bars-returned')
                actual=object_bar_state(rows)
                if actual=='visible':
                    result='effect'
                    break
                if time.monotonic()>deadline:
                    raise ValueError(('Line and Filling not shown',actual))
                time.sleep(.5)
        except Exception as exc:
            actual=str(exc)
            raise
        finally:
            self.shot(prefix+'bars-final')
            self.evidence.record(entry,prefix+'show-line-and-filling','visible',actual,
                                 prefix+'bars-initial.png',prefix+'bars-final.png',result,artifacts=artifacts)

    def blank_paper(self):
        # The initial CDE pointer can still cover the center of the page
        # after parking in the workspace. Verify arrival over the first
        # tool before checking every page pixel, without sending a click.
        before,rows=self.scan('preflight')
        row,=[r for r in rows if r['source']=='modules/sdraw/toolbar/toolbar.xml'
              and r['command']=='.uno:Line']
        (x,y),=row['centers']
        self.position(x,y)
        target=self.editor('line-hover')
        box=(x-8,y-8,x+8,y+8)
        if not ImageChops.difference(before.crop(box),target.crop(box)).getbbox():
            raise ValueError('pointer did not reach Line')
        if geometry(self.editor('blank'),'rectangle')!='empty':
            raise ValueError('require a blank page')

    def await_shape(self,name,want):
        # The preview can finish before the page. Never accept the preview
        # alone, issue a second drag, or force an expose to complete a test.
        start=time.monotonic()
        attempt=0
        while True:
            tag=name if not attempt else name+'-'+str(attempt)
            frame=self.editor(tag)
            state=geometry(frame,want)
            elapsed=time.monotonic()-start
            with (self.folder/'draw-paint.jsonl').open('a') as out:
                print(json.dumps(dict(frame=tag,elapsed=elapsed,want=want,state=state)),file=out)
            if state==want:
                return state
            if elapsed>=10:
                raise ValueError((name,'canvas did not settle',want,state))
            time.sleep(.25)
            attempt+=1


class Shapes(CanvasToolbar):
    def disabled_history(self,cmd,case):
        entry=self.evidence.resolve('modules/sdraw/menubar/menubar.xml','.uno:'+cmd)
        self.position(157,217)
        before=self.editor(case+'-before')
        expected='disabled, page unchanged'
        observed='unverified menu'
        outcome='blocked'
        try:
            self.click(72,41)
            time.sleep(1)
            menu=self.shot(case+'-menu')
            if not disabled(menu,cmd):
                raise ValueError('expected disabled '+cmd)
            y=disabled_labels[cmd][0]
            self.send(f'mouse_move 15 {y-41}')
            outcome='failed'
            try:
                self.send('mouse_button 1')
            finally:
                self.send('mouse_button 0',1)
            after=self.shot(case+'-attempt')
            if disabled(after,cmd):
                self.send('sendkey esc',1)
            self.position(157,217)
            result=self.editor(case+'-returned')
            if before.crop(page).tobytes()!=result.crop(page).tobytes():
                raise ValueError('disabled history action changed drawing')
            # The page is to the right of the Edit menu. Also require that
            # the pulldown really closed, including under keyboard focus.
            if disabled(result,cmd):
                raise ValueError('Edit remained posted')
            observed=expected
            outcome='disabled'
        except Exception as error:
            observed=str(error)
            raise
        finally:
            self.shot(case+'-after')
            self.evidence.record(entry,case,expected,observed,case+'-before.png',case+'-after.png',outcome)

    def shape(self, name, command):
        def observe(before):
            self.editor(name+'-selected')
            self.drag(540,350,170,136)
            self.send('sendkey esc',1)
            self.position(157,217)
            return self.await_shape(name+'-result',name)
        self.exercise('toolbar','.uno:'+command,name,name,observe)

    def verify(self, name, kind):
        self.send('sendkey esc',1)
        self.position(157,217)
        return self.await_shape(name,kind)

    def run_shapes(self):
        self.blank_paper()
        for name,command in [('line','Line'),('ellipse','BasicShapes.ellipse')]:
            self.shape(name,command)
            self.disabled_history('Redo',name+'-no-redo')
            self.exercise('standardbar','.uno:Undo',name+'-undo','empty',
                          lambda before:self.verify(name+'-removed','empty'))
            self.exercise('standardbar','.uno:Redo',name+'-redo',name,
                          lambda before:self.verify(name+'-toolbar-restored',name))
            self.exercise('standardbar','.uno:Undo',name+'-second-undo','empty',
                          lambda before:self.verify(name+'-second-removal','empty'))
            self.edit_menu('Redo',name+'-menu-redo',name,
                           lambda before:self.verify(name+'-redrawn',name))
            self.edit_menu('Undo',name+'-menu-undo','empty',
                           lambda before:self.verify(name+'-erased','empty'))
            self.disabled_history('Undo',name+'-no-undo')
        self.shape('rectangle','BasicShapes.rectangle')
        # A uniquely identified selection is required before manipulating it.
        for run in (1,2):
            case='rectangle'+str(run)
            if self.edit_menu_clipboard:
                def selected_all(before):
                    self.position(157,217)
                    return rectangle_selection(before,self.editor(case+'-handles'))
                self.edit_menu('SelectAll',case+'-all','eight selection handles',selected_all)
            else:
                self.click(625,415)
            self.position(157,217)
            selected=self.editor(case+'-selected')
            base='rectangle-after' if run==1 else 'rectangle1-restored'
            with Image.open(self.folder/(base+'.png')) as plain:
                change=ImageChops.difference(plain.crop(page),selected.crop(page)).getbbox()
            if not change or change[2]-change[0]<145 or change[3]-change[1]<110:
                raise ValueError('selection handles were not observed')
            self.clipboard_action('Cut',case+'-cut','empty',
                          lambda before:self.verify(case+'-absent','empty'))
            self.clipboard_action('Paste',case+'-paste','rectangle',
                          lambda before:self.verify(case+'-restored','rectangle'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--edit-menu',action='store_true')
    args=parser.parse_args()
    desk=Shapes(args.vm,'draw',args.output)
    desk.edit_menu_clipboard=args.edit_menu
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,'draw',args.receipt)
        desk.icons=args.icons
        desk.run_shapes()
