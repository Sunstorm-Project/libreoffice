"""Check the 21 and 42 glyphs in the two observed GX Calc toolbar layouts."""
import sys
from PIL import Image
def bitmap(path):
    # Ignore palette noise while retaining the entire digit shapes.
    return Image.open(path).convert('L').point(lambda v: 255 if v>=150 else 0)
def verify(saved,reopened):
    expected=bitmap(saved).crop((100,174,120,202))
    assert all(part.histogram()[0]>10 for part in
               (expected.crop((0,0,20,13)),expected.crop((0,16,20,28))))
    actual=bitmap(reopened)
    for x,y in [(100,174),(105,151)]:
        if actual.crop((x,y,x+20,y+28)).tobytes()==expected.tobytes():
            return x,y
    raise AssertionError('cell glyphs differ')
if __name__=='__main__':print('matched cells',verify(*sys.argv[1:]))
