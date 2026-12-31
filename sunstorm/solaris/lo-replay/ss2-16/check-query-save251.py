# SPDX-License-Identifier: MPL-2.0
"""Offline checks using two captured prompts and three edited archives."""
import argparse
import json
from pathlib import Path
import runpy

from PIL import Image

driver=runpy.run_path(str(Path(__file__).with_name('exercise-query-save251.py')))
locate=driver['locate']
parser=argparse.ArgumentParser(description=__doc__)
for name in ('inventory','tree','writer','calc','draw'):
    parser.add_argument(name,type=Path)
parser.add_argument('frames',type=Path,nargs='+')
args=parser.parse_args()


def reject(operation,*values):
    try:
        operation(*values)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


entries=[json.loads(row) for row in args.inventory.read_text().splitlines()]
buttons=[e['detail'] for e in entries if e['control'].startswith(driver['source']+'#')
         and e['kind']=='GtkButton' and e['app']=='shared']
assert buttons==list(driver['labels'])
for path in args.frames:
    with Image.open(path) as image:
        frame=image.convert('RGB')
    targets=locate(frame)
    assert list(targets)==buttons
    moved=Image.new('RGB',frame.size)
    moved.paste(frame,(-21,11))
    assert locate(moved)=={key:(x-21,y+11) for key,(x,y) in targets.items()}
    reject(locate,frame.crop((0,0,800,600)))
    reject(locate,Image.new('RGB',frame.size))
    for x,y in targets.values():
        broken=frame.copy()
        broken.paste('white',(x-97,y-10,x-1,y+10))
        reject(locate,broken)
    wrong=frame.copy()
    wrong.paste('black',(480,370,680,395))
    reject(locate,wrong)

for app,ext in driver['docs']['exts'].items():
    desk=object.__new__(driver['Query'])
    desk.app=app
    desk.blank=(args.tree/('blank.'+ext)).read_bytes()
    edited=getattr(args,app).read_bytes()
    desk.expected=driver['docs']['verify'](app,edited)
    desk.verify_return('save',edited)
    desk.verify_return('discard',desk.blank)
    reject(desk.verify_return,'save',desk.blank)
    reject(desk.verify_return,'discard',edited)
    command=desk.fixture_command()
    for name in ('discard','save','returned'):
        line=command(name,initial=name!='returned')
        assert len(line.encode('ascii'))<256 and 'document-failed' in line
        assert ('mkdir ' in line)==(name!='returned')
print('Verified prompt identity, ordered labels, archive gates and terminal commands')
