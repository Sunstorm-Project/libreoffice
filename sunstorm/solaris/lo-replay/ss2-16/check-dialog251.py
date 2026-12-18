"""Check actual process results independently of the presence of screenshots."""
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
shots=base.parent/'ss2-ui64'
samples=base.parent/'ss2-ui32'
verify=runpy.run_path(str(base.parent/'media251/verify-saved.py'))['verify']
for app in [a for a in sys.argv[2:] if a!='--native']:
    prefix=sys.argv[1]
    name=prefix+app
    ext={'writer':'odt','calc':'ods','draw':'odg'}[app]
    lines=(shots/(name+'.trace')).read_text().splitlines()
    responses=[row for row in lines if 'response=' in row]
    if '--native' in sys.argv:
        assert responses==['weld251 native response=0','weld251 native response=2'],responses
        assert not any('materialized VCL' in row for row in lines),lines
        assert sum('querysavedialog.ui eligible=1' in row for row in lines)==2,lines
    else:
        assert responses==['dialog251 Motif response=0','dialog251 Motif response=2'],responses
    for action in ('query','cancel','repeat'):
        assert (shots/(name+'-'+action+'.png')).stat().st_size>0
    data=(samples/(prefix+'strip-'+app+'.'+ext)).read_bytes()
    print(name)
    verify(data,'.'+ext)
