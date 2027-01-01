# SPDX-License-Identifier: MPL-2.0
"""Open enabled direct submenus on private documents without invoking leaves.

Match the ordered Motif arrows to the actual parent population. A visible
child must be corroborated by its own native population and exact installed
path. Dynamic rows are retained separately, never guessed from a caption.
"""
import argparse
import json
from pathlib import Path
import runpy
import time
from PIL import Image, ImageChops

here=Path(__file__).resolve().parent
top=runpy.run_path(str(here/'exercise-headings251.py'))
probe=runpy.run_path(str(here/'menu-observations251.py'))
light=(220,222,229)
shadow=(93,96,105)
base=(174,178,195)
active=(147,151,165)


def arrow(frame,x,y):
    # Motif 1.2 highlights the armed row and reverses the bevel of
    # its cascade indicator. The inner triangle keeps the CDE background.
    pixels=frame.load()
    if pixels[x,y] not in (light,shadow):
        return None
    armed=pixels[x,y]==shadow
    a,b,c,d=(shadow,light,active,base) if armed else (light,shadow,base,base)
    for j,row in enumerate(('aacccccc','addacccc','addddacc','adddddda','adddddda',
                            'addddddb','addddddb','addddbcc','addbcccc','abcccccc') if armed else
                           ('aacccccc','aaaacccc','aaaaaacc','aaddaaaa','aaddddaa',
                            'aaddddbb','aaddbbbb','aabbbbcc','abbbcccc','abcccccc')):
        if any(pixels[x+i,y+j]!=(a,b,c,d)['abcd'.index(k)] for i,k in enumerate(row)):
            return None
    return armed


def targets(frame,span):
    left=top['pane'](frame,span)
    pixels=frame.load()
    right=span[1]+16
    while right<frame.width and pixels[right,50]==light:
        right+=1
    bottom=53
    while bottom<frame.height and pixels[left,bottom]==light:
        bottom+=1
    if (right-left<90 or bottom<76 or
        any(pixels[right-1,y]!=shadow for y in range(53,bottom-2)) or
        any(pixels[x,bottom-1]!=shadow for x in range(left+2,right))):
        raise ValueError('incomplete parent pane')
    ys=[y+5 for y in range(53,bottom-10) if arrow(frame,right-16,y) is not None]
    return left,right,ys


def child(frame,left,right,y):
    if arrow(frame,right-16,y-5) is not True:
        raise ValueError('cascade not armed')
    # Motif overlaps the parent border by five pixels. Vertical position
    # may shift to keep the bottom of a long menu inside the screen.
    pixels=frame.load()
    found=[]
    for forward in (True,False):
        x=right-5 if forward else left+4
        edge=light if forward else shadow
        if pixels[x,y]!=edge:
            continue
        t=b=y
        while t and pixels[x,t-1]==edge:
            t-=1
        while b<frame.height and pixels[x,b]==edge:
            b+=1
        if not forward:
            t-=1
        if t<0 or b-t<22:
            continue
        if forward:
            l=r=x
            while r<frame.width and pixels[r,t]==light:
                r+=1
        else:
            l=r=x+1
            while l and pixels[l-1,b-1]==shadow:
                l-=1
            l-=1
        if l<0 or r-l<50:
            continue
        if (any(pixels[i,t]!=light or pixels[i,b-1]!=shadow for i in range(l+2,r-2))
            or any(pixels[l,j]!=light or pixels[r-1,j]!=shadow for j in range(t+2,b-2))):
            continue
        ink=frame.crop((l+12,t+3,r-6,b-3))
        if ink.convert('L').histogram()[0]<12:
            # A pane may be entirely insensitive. Require paired CDE shadows.
            p=ink.load()
            if sum(p[i,j]==shadow and p[i+1,j+1]==light
                   for j in range(ink.height-1) for i in range(ink.width-1))<16:
                continue
        found.append((l,t,r,b))
    if len(found)!=1:
        raise ValueError(('expected one visible submenu',y,found))
    return found[0]


def bindings(entries,app,trace):
    # Repeated populations may include extra pointer crossings. Only
    # accept an identical parent definition each time it is observed.
    commands=top['commands'](app)
    roots={probe['token'](s):s for s in commands}
    if len(roots)!=len(commands):
        raise ValueError('heading collision')
    parents={}
    opened=set()
    for row in probe['reconcile'](entries,app,trace.decode('ascii').splitlines()):
        path=row['path']
        if row['area']!='menubar' or not path or path[0] not in roots:
            continue
        if len(path)==1:
            groups=parents.setdefault(roots[path[0]],{})
            rows=groups.setdefault(row['pane'],[])
            if row['enabled'] and row['kind']=='cascade':
                rows.append((row['token'],row['state'],row['candidates']))
        elif len(path)==2:
            opened.add(tuple(path))
    result={}
    for command in commands:
        if not parents.get(command):
            raise ValueError(('missing parent',command))
        rows=list(parents[command].values())
        if any(row!=rows[0] for row in rows[1:]):
            raise ValueError(('unstable parent',command))
        result[command]=rows[0]
    return result,opened


def audit(folder,app,entries):
    mapping,opened=bindings(entries,app,(folder/'menus.trace').read_bytes())
    with Image.open(folder/'headings.png') as frame:
        spans=top['headings'](app,frame)
    index={r['control']:r for r in entries}
    results=[]
    for command,span in zip(top['commands'](app),spans):
        parent='scan-'+command[5:]
        with Image.open(folder/(parent+'-posted.png')) as posted:
            left,right,ys=targets(posted,span)
            rows=mapping[command]
            if len(rows)!=len(ys):
                raise ValueError(('cascade count mismatch',command,len(rows),ys))
            with Image.open(folder/(parent+'-restored.png')) as restored, Image.open(folder/(parent+'-before.png')) as before:
                top['headings'](app,restored)
                rect=(left,50,left+115,100)
                if restored.crop(rect).tobytes()!=before.crop(rect).tobytes():
                    raise ValueError(('toolbar not restored',command))
            for i,(y,(token,state,candidates)) in enumerate(zip(ys,rows)):
                name=parent+'-'+str(i)
                result=dict(case=name,parent=parent,token=token,y=y,state=state)
                results.append(result)
                if state!='offered':
                    continue
                key,=candidates
                entry=index[key]
                if entry['parents']!=[command] or entry['kind']!='cascade':
                    raise ValueError(('incorrect menu binding',entry))
                result['control']=key
                try:
                    if (probe['token'](command),token) not in opened:
                        raise ValueError('no native child population')
                    with Image.open(folder/(name+'.png')) as frame:
                        bounds=child(frame,left,right,y)
                        if not ImageChops.difference(posted.crop(bounds),frame.crop(bounds)).getbbox():
                            raise ValueError('unchanged child pane')
                        result['bounds']=list(bounds)
                except ValueError as error:
                    result['error']=str(error)
    if not any('control' in r for r in results):
        raise ValueError('no installed submenus matched')
    return results


class Cascades(top['Headings']):
    def edit(self):
        source=f'modules/s{self.app}/menubar/menubar.xml'
        headings=[r['command'] for r in self.evidence.entries if r['app']==self.app
                  and r['control'].rsplit('#',1)[0]==source and r['kind']=='cascade'
                  and not r['parents']]
        if headings!=top['commands'](self.app):
            raise ValueError('installed heading order changed')
        self.position(157,217)
        spans=top['headings'](self.app,self.editor('headings'))
        for command,span in zip(top['commands'](self.app),spans):
            label='scan-'+command[5:]
            before=self.editor(label+'-before')
            top['headings'](self.app,before)
            x=sum(span)//2
            self.click(x,41,trace=label)
            time.sleep(1)
            left,right,ys=targets(self.shot(label+'-posted'),span)
            last=41
            for i,y in enumerate(ys):
                # Pointer stays inside the parent. No leaf clicks or
                # keyboard activation, including on unexpected layouts.
                while last<y:
                    dy=min(60,y-last)
                    self.send('mouse_move 0 '+str(dy))
                    last+=dy
                deadline=time.monotonic()+6
                while True:
                    frame=self.shot(label+'-'+str(i))
                    try:
                        child(frame,left,right,y)
                        break
                    except ValueError:
                        if time.monotonic()>=deadline:
                            break
                        time.sleep(.4)
            for attempt in range(2):
                self.send('sendkey esc',1)
                restored=self.shot(label+'-dismiss-'+str(attempt))
                try:
                    top['pane'](restored,span)
                except ValueError:
                    break
            self.position(157,217)
            restored=self.editor(label+'-restored')
            top['headings'](self.app,restored)
            if restored.crop((left,50,left+115,100)).tobytes()!=before.crop((left,50,left+115,100)).tobytes():
                raise ValueError(('pane not dismissed',command))
        return top['docs']['Documents'].edit(self)

    def run_document(self):
        super().run_document()
        results=audit(self.folder,self.app,self.evidence.entries)
        (self.folder/'cascades.json').write_text(json.dumps(results,indent=2)+'\n')
        entries={e['control']:e for e in self.evidence.entries}
        for row in results:
            if 'control' not in row:
                continue
            name,parent=row['case'],row['parent']
            expected='armed arrow and populated child'
            self.evidence.record(entries[row['control']],name,expected,row.get('error',expected),
                parent+'-posted.png',name+'.png','failed' if 'error' in row else 'effect',
                artifacts=('menus.trace','cascades.json',parent+'-restored.png',parent+'-before.png'))
        if any('error' in r for r in results):
            raise ValueError('submenu did not open')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=top['titles'])
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Cascades(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=top['docs']['tools']['Evidence'](
            args.output,args.inventory,args.vm,desk.app,args.receipt)
        desk.icons=args.icons
        desk.run_document()
