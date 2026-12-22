# SPDX-License-Identifier: MPL-2.0
"""Exercise unaligned table boundaries, physical fragmentation and rejection."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

ops = runpy.run_path(str(Path(__file__).with_name('table-reads251.py')))
table = ops['config']
prefix = ops['base']
regions = {table: [(5,13,'one'), (13,515,'two'), (516,1511,'three')]}
# Include every required UFS class. Logical sectors are deliberately shuffled.
files = ['[swap]',prefix+'soffice.bin',prefix+'libswlo.so',prefix+'libstdc++.so.6',
         prefix+'libuno_sal.so.3',prefix+'other','/usr/openwin/lib/libX11.so']
rows = [(512*i,512,0,name) for i,name in enumerate(files)]
offsets = [1024,0,512]
rows.extend((8192+i*1024,512,pos,prefix+table) for i,pos in enumerate(offsets))


def test(folder, records, layout=regions):
    path = folder/'map.tsv'
    path.write_text(''.join('%d\t%d\t%d\t%s\n'%row for row in records))
    return list(ops['ranges'](path, layout))


with TemporaryDirectory() as directory:
    folder = Path(directory)
    spans = test(folder, rows)
    for i,pos in enumerate(offsets):
        first = 8192+i*1024
        for j in range(512):
            (file,key,x,y), = [kind for a,b,kind in spans if a <= first+j < b]
            expected = next((k for a,b,k in regions[table] if a<=pos+j<b),'rest')
            if file!=table or not x<=pos+j<y or expected!=key:
                raise ValueError((file,pos,j,expected,key,x,y))
    for broken in (rows[:-1],rows+[(32768,512,0,prefix+table)],rows+[(10240,512,0,'other')]):
        try:
            test(folder,broken)
        except ValueError:
            continue
        raise ValueError('accepted invalid extent map')
    # An incoming range can replace a different sector of the same table.
    # Total byte coverage alone would accept the duplicate.
    duplicate = rows[:-1]+[(10240,512,0,prefix+table)]
    try:
        test(folder, duplicate, {table: [(0,1536,'full')]})
    except ValueError:
        pass
    else:
        raise ValueError('accepted repeated sector in place of another')
print('1536 byte positions and four invalid extent maps passed')
