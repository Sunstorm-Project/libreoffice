# SPDX-License-Identifier: MPL-2.0
"""Negative and positive archive fixtures for the on-screen popup cases."""
import io
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

here = Path(__file__).resolve().parent
trial = runpy.run_path(str(here/'exercise-palette251.py'))
Evidence = trial['docs']['tools']['Evidence']
evidence = object.__new__(Evidence)
evidence.entries = list(runpy.run_path(str(here/'control-results251.py'))['rows'](Path(sys.argv[1])))
verify = trial['verify']
names = ' '.join(f'xmlns:{key}="{value}"' for key,value in trial['ns'].items())


def check(app, content, valid):
    kind={'writer':'text','calc':'spreadsheet','draw':'graphics'}[app]
    xml=f'<office:document-content {names}><office:body>{content}</office:body></office:document-content>'
    stream=io.BytesIO()
    with ZipFile(stream,'w') as z:
        z.writestr('mimetype','application/vnd.oasis.opendocument.'+kind)
        z.writestr('content.xml',xml)
    try:
        result=verify(app,stream.getvalue())
    except ValueError:
        if valid:
            raise
    else:
        if not valid or result!=trial['cases'][app][-1]:
            raise AssertionError((app,content,result))


for app,(bar,parent,resource,child,*_) in trial['cases'].items():
    evidence.app=app
    prefix='modules/s'+app+'/'
    evidence.resolve(prefix+'toolbar/'+bar+'.xml','.uno:'+parent,'native')
    evidence.resolve(prefix+resource+'.xml','.uno:'+child)

field='<text:page-number>1</text:page-number>'
text='<office:text><text:p>12345</text:p><text:p>67890'+field+'</text:p></office:text>'
check('writer',text,True)
check('writer',text.replace(field,'1'),False)
check('writer',text.replace('page-number','page-count'),False)
check('writer',text.replace('12345','12346'),False)
row='<table:table-row><table:table-cell{}/></table:table-row>'
sheet=('<office:spreadsheet><table:table>'+row.format('')+row.format(' office:value="21"')+
       row.format(' table:formula="of:=[.A2]*2" office:value="42"')+'</table:table></office:spreadsheet>')
check('calc',sheet,True)
check('calc',sheet.replace(row.format(''),''),False)
check('calc',sheet.replace('.A2','.A1'),False)
check('calc',sheet.replace('42','21'),False)
drawing=('<office:drawing><draw:page><draw:custom-shape><draw:enhanced-geometry draw:type="rectangle"/>'
         '</draw:custom-shape></draw:page></office:drawing>')
check('draw',drawing,True)
check('draw',drawing.replace('rectangle','ellipse'),False)
print('Resolved popup controls and checked field, row-reference and shape archive verdicts')

if len(sys.argv)>2:
    import json
    from PIL import Image
    for app,(_,parent,_,_,label,_) in trial['cases'].items():
        folder=Path(sys.argv[2])/app/'popup'
        rows=json.loads((folder/'popup-before.json').read_text())
        center,=next(r for r in rows if r['command']=='.uno:'+parent)['centers']
        with Image.open(folder/'popup-menu.png') as frame:
            trial['first_row'](frame,center,label)
            try:
                trial['first_row'](frame,center,'Incorrect')
            except ValueError:
                pass
            else:
                raise AssertionError('wrong row accepted')
        with Image.open(folder/'popup-before.png') as frame:
            try:
                trial['first_row'](frame,center,label)
            except ValueError:
                pass
            else:
                raise AssertionError('missing popup accepted')
    print('Three SS2 popup captions verified, wrong labels and closed menus rejected')
