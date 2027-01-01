# SPDX-License-Identifier: MPL-2.0
"""Navigation controls in the fixed 8-bit, one-sheet or one-page fixture."""
from pathlib import Path
import runpy
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile
from PIL import Image

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
base=(174,178,195)
shadow=(93,96,105)
light=(220,222,229)
ink=(0,0,0)
order=('first','prev','next','last','add')
# X bitmap rows, low bit on the left. Check the endpoint bars too.
patterns=((66,98,114,122,126,122,114,98,66),
          (64,96,112,120,124,120,112,96,64),
          (2,6,14,30,62,30,14,6,2),
          (66,70,78,94,126,94,78,70,66),
          (0,8,8,8,127,8,8,8,0))


def coords(pattern):
    points=[(x,y) for y,bits in enumerate(pattern) for x in range(8) if bits&(1<<x)]
    return {(x-min(i for i,_ in points),y-min(j for _,j in points)) for x,y in points}


def mark(frame,app,i):
    if app not in ('calc','draw') or frame.size!=(1152,900):
        raise ValueError('expected maximized Calc or Draw')
    first=11 if app=='calc' else 182
    left=first+20*i
    color=ink if i==4 else shadow
    if any(frame.getpixel((left,y))!=light or frame.getpixel((left+19,y))!=shadow
           for y in range(852,870)):
        raise ValueError(('unexpected navigation button',order[i]))
    pixels=frame.crop((left+1,852,left+19,870))
    points={(x,y) for y in range(18) for x in range(18) if pixels.getpixel((x,y))!=base}
    if not points or any(pixels.getpixel(point)!=color for point in points):
        raise ValueError(('blank or wrong navigation color',order[i]))
    x0=min(x for x,_ in points)
    y0=min(y for _,y in points)
    if not 4<=x0<=7 or not 3<=y0<=6 or {(x-x0,y-y0) for x,y in points}!=coords(patterns[i]):
        raise ValueError(('wrong navigation mark',order[i]))


def marks(frame,app):
    for i in range(5 if app=='calc' else 4):
        mark(frame,app,i)


def entries(inventory,app):
    if app=='writer':
        return []
    items=[row for row in inventory if row['control'].rsplit('#',1)[0]=='svt/ui/tabbuttons.ui'
           and row['app']=='shared' and row['area']=='form' and row['kind']=='GtkButton']
    if tuple(row['detail'] for row in items)!=order:
        raise ValueError('changed navigation controls')
    return items if app=='calc' else items[:4]


def tabs(frame,added):
    # The second tab must contain text within the tab strip. Archive
    # verification below requires the actual sheet names and cell data.
    second=frame.crop((178,854,234,868))
    if added:
        if sum(n for n,c in second.getcolors(784) if max(c)<110)<12:
            raise ValueError('second sheet label missing')
    elif second.getcolors()!=[(784,base)]:
        raise ValueError('unexpected second sheet before Add')


def workbook(data):
    return docs['verify']('calc',data,added=True)


def add_sheet(desk):
    before=desk.editor('sheet-before')
    marks(before,'calc')
    tabs(before,False)
    desk.click(100,861,trace='sheet-add')
    desk.position(157,217)
    desk.observe('sheet-added',lambda frame:tabs(frame,True))
    # Make Sheet1 the active sheet before saving, regardless of which
    # sheet Calc activated on insertion.
    desk.click(141,861,trace='sheet-first')
    desk.position(157,217)
    desk.observe('sheet-first-selected',desk.show_content)


def check_add(folder,proof):
    for name in ('sheet-before.png','sheet-added.png','sheet-first-selected.png','returned-before-close.png'):
        if name=='sheet-before.png' or name in proof:
            with Image.open(folder/name) as frame:
                tabs(frame,name!='sheet-before.png')
    if 'saved.ods' in proof:
        saved=(folder/'saved.ods').read_bytes()
        workbook(saved)
        if 'returned.ods' in proof and saved!=(folder/'returned.ods').read_bytes():
            raise ValueError('changed two-sheet workbook')


add_proof=('sheet-add-target.png','sheet-add-pressed.png','sheet-first-selected.png',
           'returned-before-close.png','saved.ods','returned.ods')
add_result='one empty sheet added and retained'
arrow_result='inactive navigation arrow visible'
first='StatusBarVisible-before.png'
last='StatusBarVisible-restored.png'


def results(folder,app,inventory):
    rows=entries(inventory,app)
    if not rows:
        return []
    for name in (first,last):
        with Image.open(folder/name) as frame:
            marks(frame,app)
    records=[(entry,'disabled',arrow_result,first,last,()) for entry in rows[:4]]
    if app=='calc':
        with Image.open(folder/'sheet-before.png') as frame:
            marks(frame,app)
        check_add(folder,add_proof+('sheet-added.png',))
        records.append((rows[4],'effect',add_result,'sheet-before.png','sheet-added.png',add_proof))
    return records


def record_failures(desk,error):
    # Require a focused editor after restoring the status bar. A failed
    # View toggle alone tells us nothing about the arrows.
    folder=desk.folder
    if desk.app=='writer' or not (folder/'StatusBarVisible-restored-posted.png').is_file():
        return
    rows=entries(desk.evidence.entries,desk.app)
    with Image.open(folder/first) as before, Image.open(folder/last) as restored:
        for i,row in enumerate(rows):
            expected=arrow_result if i<4 else 'active Add icon visible'
            try:
                mark(before,desk.app,i)
                mark(restored,desk.app,i)
            except ValueError as problem:
                outcome,observed='failed',repr(problem)
            else:
                if i==4:
                    continue
                outcome,observed='disabled',expected
            desk.evidence.record(row,'strip-'+row['detail'],expected,observed,first,last,outcome)
    if desk.app!='calc' or not (folder/'sheet-add-target.png').is_file():
        return
    # An interrupted save is not proof that adding a sheet was broken.
    proof=[name for name in (*add_proof,'sheet-added.png') if (folder/name).is_file()]
    outcome,observed='blocked',repr(error)
    if 'sheet-add-pressed.png' in proof:
        try:
            check_add(folder,proof)
        except (BadZipFile,ParseError,KeyError,ValueError) as problem:
            outcome,observed='failed',repr(problem)
    after=next(name for name in reversed(proof) if name.endswith('.png'))
    proof.remove(after)
    desk.evidence.record(rows[4],'strip-add',add_result,observed,'sheet-before.png',
                         after,outcome,artifacts=proof)
