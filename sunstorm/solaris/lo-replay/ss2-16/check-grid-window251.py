# SPDX-License-Identifier: MPL-2.0
"""Replay captured Calc transitions. Old runs only saved changes to the grid."""
from pathlib import Path
import json
import runpy
import sys
from tempfile import TemporaryDirectory

from PIL import Image

sample=runpy.run_path(str(Path(__file__).with_name('sample-editors251.py')))
window=sample['docs']['grid_window']


def replay(folder):
    lines=(folder/'process.log').read_text().splitlines()
    assert lines[0].encode()==sample['header'].strip()
    rows=[list(map(int,s.split())) for s in lines[1:]]
    checkpoints=sample['grid_checkpoints']
    original=checkpoints(folder,rows)
    frames=[]
    for line in (folder/'grid.jsonl').read_text().splitlines():
        f=json.loads(line)
        path=folder/f"grid-{f['begin']:.3f}.png"
        if not path.exists():
            continue
        with Image.open(path) as image:
            maximized,blank=window(image.convert('RGB'))
        if 'maximized' in f:
            assert (maximized,blank)==(f['maximized'],f['blank'])
        frames.append(dict(f,maximized=maximized,blank=blank))
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'grid.jsonl').write_text(''.join(json.dumps(f)+'\n' for f in frames))
        result=checkpoints(root,rows)
    for name in ('grid','lines','cells','guide'):
        assert result[name]['elapsed']==original[name]['elapsed']
    assert result['window']['elapsed']<=result['blank_client']['elapsed']<result['grid']['elapsed']
    assert not result['grid']['blank'] and result['lines']['maximized']
    assert result['lines']['elapsed']<=result['cells']['elapsed']
    for key,point in result.items():
        print(folder.parent.name,key,round(point['elapsed'],3),point['sample'],
              point['disk']['rd_bytes'],point.get('process',{}).get('userMs'))


if __name__=='__main__':
    if len(sys.argv)<2:
        raise SystemExit('supply Calc sample directories with captured frames')
    for arg in sys.argv[1:]:
        replay(Path(arg))
