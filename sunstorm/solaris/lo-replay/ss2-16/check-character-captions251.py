# SPDX-License-Identifier: MPL-2.0
"""Replay 8-bit Writer dialog captures and reject each damaged caption."""
from pathlib import Path
from PIL import Image
import runpy
import sys

font=runpy.run_path(str(Path(__file__).with_name('exercise-font-effects251.py')))
tools=font['tools']
old,new,selected=map(Path,sys.argv[1:])
for run in (1,2):
    name=f'color{run}-dialog.png'
    with Image.open(old/name) as prior, Image.open(new/name) as current:
        for frame in (prior,current):
            assert tools['character_cancel'](frame) and tools['character_preview'](frame)
        assert not tools['disabled_captions'](prior)
        assert tools['disabled_captions'](current)
        for box in ((338,592,420,610),(461,592,539,610),(472,415,600,433)):
            blank=current.copy()
            blank.paste((174,178,195),box)
            assert not tools['disabled_captions'](blank)
with Image.open(selected/'outlinecb-302-before.png') as frame:
    assert font['selection_preview'](frame,302)
    assert not font['selection_preview'](frame,303)
    assert tools['disabled_captions'](frame)
    for name in ('individualwordscb','hiddencb','reset'):
        font['target'](frame,name)
for name in ('outlinecb-302','shadowcb-303'):
    with Image.open(selected/(name+'-before.png')) as before, Image.open(selected/(name+'-checked.png')) as marked:
        point=font['target'](before,name.split('-')[0])
        assert not font['FontEffects'].checked(before,*point)
        assert font['FontEffects'].checked(marked,*point)
print('Repeated and selected Writer captions passed. Stippled and erased captions rejected.')
