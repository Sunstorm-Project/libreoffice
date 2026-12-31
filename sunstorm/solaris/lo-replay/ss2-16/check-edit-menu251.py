# SPDX-License-Identifier: MPL-2.0
"""Replay enabled, insensitive, shifted and ambiguous SS2 Edit captions."""
from pathlib import Path
from PIL import Image
import runpy
import sys

row=runpy.run_path(str(Path(__file__).with_name('exercise-toolbar251.py')))['edit_row']


def rejected(frame,cmd):
    try:
        row(frame,cmd)
    except ValueError:
        return
    raise ValueError('unexpected recognition of '+cmd)


writer,calc,draw=[Image.open(f).convert('RGB') for f in sys.argv[1:]]
for frame in (writer,calc,draw):
    assert row(frame,'Undo')==64
    rejected(frame,'Redo')
for frame in (writer,calc):
    assert row(frame,'Cut')==128
    assert row(frame,'Copy')==149
assert row(writer,'Paste')==170
rejected(calc,'Paste')
rejected(draw,'Cut')
rejected(draw,'Copy')
assert row(draw,'Paste')==150
# An extra word must prevent a prefix match. A duplicate must not cause
# the driver to click the first match either.
extended=writer.copy()
extended.paste(writer.crop((68,120,102,137)),(115,162))
rejected(extended,'Paste')
duplicate=writer.copy()
duplicate.paste(writer.crop((65,162,136,179)),(65,120))
rejected(duplicate,'Paste')
print('Verified Edit row recognition and refusal of ambiguous and disabled controls')
