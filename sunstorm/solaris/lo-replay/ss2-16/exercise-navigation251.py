# SPDX-License-Identifier: MPL-2.0
"""Navigation controls in the fixed 8-bit, one-sheet or one-page fixture."""
import io
from pathlib import Path
import runpy
from xml.etree import ElementTree as ET
from zipfile import ZipFile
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


def marks(frame,app):
    if app not in ('calc','draw') or frame.size!=(1152,900):
        raise ValueError('expected maximized Calc or Draw')
    first=11 if app=='calc' else 182
    for i in range(5 if app=='calc' else 4):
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
    docs['verify']('calc',data)
    ns=docs['ns']
    with ZipFile(io.BytesIO(data)) as archive:
        root=ET.fromstring(archive.read('content.xml'))
    sheets=root.findall('office:body/office:spreadsheet/table:table',ns)
    if ([s.get('{'+ns['table']+'}name') for s in sheets]!=['Sheet1','Sheet2'] or
            len(sheets[0].findall('table:table-row',ns))<2 or
            any(any(name in cell.attrib for name in ('{'+ns['office']+'}value-type',
                '{'+ns['table']+'}formula')) or ''.join(cell.itertext()).strip()
                for cell in sheets[1].iterfind('.//table:table-cell',ns))):
        raise ValueError('expected original worksheet and one empty new sheet')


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


def results(folder,app,inventory):
    rows=entries(inventory,app)
    if not rows:
        return []
    first='StatusBarVisible-before.png'
    last='StatusBarVisible-restored.png'
    for name in (first,last):
        with Image.open(folder/name) as frame:
            marks(frame,app)
    records=[(entry,'disabled','inactive navigation arrow visible',first,last,())
             for entry in rows[:4]]
    if app=='calc':
        for name,added in [('sheet-before',False),('sheet-added',True),('sheet-first-selected',True),
                           ('returned-before-close',True)]:
            with Image.open(folder/(name+'.png')) as frame:
                tabs(frame,added)
                if not added:
                    marks(frame,app)
        saved=(folder/'saved.ods').read_bytes()
        if saved!=(folder/'returned.ods').read_bytes():
            raise ValueError('changed two-sheet workbook')
        workbook(saved)
        records.append((rows[4],'effect','one empty sheet added and retained',
                        'sheet-before.png','sheet-added.png',
                        ('sheet-add-target.png','sheet-add-pressed.png','sheet-first-selected.png',
                         'returned-before-close.png','saved.ods','returned.ods')))
    return records
