# SPDX-License-Identifier: MPL-2.0
"""Post and dismiss every installed main menu before a normal ODF round trip."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import time

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
# Reviewed English 1152x900 CDE labels. Keep an independent order check
# against menubar.xml so changed captions or command order stop input.
titles={
    'writer':'d5d1ab371ee104b9aefa1eacab832dec52f10ac3ca446f5f7fe7a7948604c202',
    'calc':'cf669b6bf12a92fb784def22916b062e0111b769fa00c8506b70cc49db842c07',
    'draw':'3cdc6954f49b5757174ba7a28174cd91a89e9a4a27d357233be7ad4498fac24c',
}
common='PickList EditMenu ViewMenu InsertMenu FormatMenu '
middle={'writer':'FormatStylesMenu TableMenu FormatFormMenu',
        'calc':'FormatStylesMenu SheetMenu DataMenu','draw':'PageMenu ShapeMenu'}


def commands(app):
    return ['.uno:'+s for s in (common+middle[app]+' ToolsMenu WindowList HelpMenu').split()]


def headings(app,frame):
    if frame.size!=(1152,900):
        raise ValueError('unexpected CDE geometry')
    ink=frame.crop((5,32,600,49)).convert('L').point(lambda p:255 if p==0 else 0)
    if sha256(ink.tobytes()).hexdigest()!=titles[app]:
        raise ValueError(('unrecognized main menu',app))
    ranges=[]
    for x,occupied in enumerate(ink.getprojection()[0],5):
        if occupied:
            if not ranges or x-ranges[-1][1]>7:
                ranges.append([x,x])
            ranges[-1][1]=x
    if len(ranges)!=len(commands(app)):
        raise ValueError(('unresolved captions',ranges))
    return ranges


def pane(frame,span):
    # The two-pixel raised left edge must meet this specific heading,
    # with a matching horizontal edge and visible text inside the pane.
    pixels=frame.load()
    light=(220,222,229)
    start,end=span
    edges=[x for x in range(start-12,start-3)
           if all(pixels[j,y]==light for j in (x,x+1) for y in range(55,91))]
    if len(edges)!=1:
        raise ValueError(('missing or ambiguous posted menu',span,edges))
    left=edges[0]
    if not all(pixels[x,y]==light for y in (50,51) for x in range(end+12,end+54)):
        raise ValueError('missing menu top edge')
    text=frame.crop((left+13,55,left+102,94)).convert('L')
    if text.histogram()[0]<16:
        raise ValueError('no readable menu rows')
    return left


class Headings(docs['Documents']):
    def edit(self):
        source=f'modules/s{self.app}/menubar/menubar.xml'
        entries=[r for r in self.evidence.entries if r['control'].rsplit('#',1)[0]==source
                 and r['app']==self.app and r['kind']=='cascade' and not r['parents']]
        if [r['command'] for r in entries]!=commands(self.app):
            raise ValueError('installed main menu order differs from reviewed labels')
        self.position(157,217)
        for entry,span in zip(entries,headings(self.app,self.editor('headings'))):
            case='post-'+entry['command'][5:]
            before=self.editor(case+'-before')
            headings(self.app,before)
            outcome='failed'
            expected='populated pane at heading, Escape restores menu and toolbar'
            posted=case+'-posted'
            try:
                self.click(sum(span)//2,41,trace=case)
                time.sleep(1)
                frame=self.shot(posted)
                left=pane(frame,span)
                self.send('sendkey esc',1)
                self.position(157,217)
                restored=self.editor(case+'-restored')
                headings(self.app,restored)
                rect=(left,50,left+115,100)
                if restored.crop(rect).tobytes()!=before.crop(rect).tobytes():
                    raise ValueError('menu failed to restore toolbar')
                outcome='effect'
                observed=expected
            except Exception as error:
                observed=repr(error)
                if not (self.folder/(posted+'.png')).exists():
                    self.shot(posted)
                raise
            finally:
                artifacts=[case+suffix+'.png' for suffix in ('-target','-pressed','-restored')
                           if (self.folder/(case+suffix+'.png')).exists()]
                self.evidence.record(entry,case,expected,observed,case+'-before.png',
                                     posted+'.png',outcome,artifacts=artifacts)
        return super().edit()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=titles)
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Headings(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.run_document()
