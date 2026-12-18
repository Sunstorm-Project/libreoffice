"""Compare actual accelerator first-use traces with the packaged sets."""
from pathlib import Path
from collections import Counter
import runpy,sys
from PIL import Image,ImageChops
registry=Path(sys.argv[1])/'libreoffice/share/registry'
full={p.name for p in registry.glob('*.xcu251')}
assert len(full)>2
base=Path(__file__).resolve().parent.parent
ui=base/'ss2-ui64'
for tag in sys.argv[2:]:
    paths=Counter(line.rsplit('/',1)[-1] for line in (ui/(tag+'.log')).read_text().splitlines() if line.startswith('keys251 '))
    print(tag,len(paths),'sets',sum(paths.values()),'loads',flush=True)
    if set(paths)!=full: print(sorted(paths))
    again=Counter(line.rsplit('/',1)[-1] for line in (ui/(tag+'-again.log')).read_text().splitlines() if line.startswith('keys251 '))
    assert paths==again
    assert paths and all(n==1 for n in paths.values())
    doc=base/'ss2-ui32'/(tag+'-strip-calc.ods')
    runpy.run_path(str(base/'media251/verify-saved.py'))['verify'](doc.read_bytes(),'.ods')
    expected=full if tag==sys.argv[2] else {k for k in full if '.sheet.SpreadsheetDocument.' in k}
    assert set(paths)==expected,(set(paths)-expected,expected-set(paths))
    def crop(step):
        return Image.open(ui/(tag+'-'+step+'.png')).convert('RGB').crop((435,344,730,573))
    assert ImageChops.difference(crop('shortcut'),crop('again')).getbbox() is None
    assert ImageChops.difference(crop('blank'),crop('shortcut')).getbbox()
