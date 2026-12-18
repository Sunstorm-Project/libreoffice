"""Check all three button faces against the verified Solaris GX Motif bridge."""
import sys
from pathlib import Path
from PIL import Image,ImageChops
root=Path(__file__).resolve().parent.parent/'ss2-ui64'
def buttons(name):
    with Image.open(root/(name+'.png')) as im:
        assert im.size==(1152,900)
        return im.convert('RGB').crop((369,518,783,562))
for app in sys.argv[2:]:
    expected=buttons('motif2-'+app+'-query')
    for phase in ['query','repeat']:
        name=sys.argv[1]+app+'-'+phase
        delta=ImageChops.difference(expected,buttons(name))
        print(name,delta.getbbox())
        assert not delta.getbbox(), 'button pixels changed'
