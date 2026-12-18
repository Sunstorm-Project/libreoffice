"""Exercise the exact translation function against a Solaris xmodmap -pk dump."""
import subprocess as sp, tempfile, re, sys
from pathlib import Path
rows={}
for line in Path(sys.argv[1]).read_text().splitlines():
    keys=re.findall(r'0x([a-fA-F0-9]+)',line)
    if keys: rows[int(line.split()[0])]=[int(k,16) for k in keys]
expected={8:0xff1b,10:0xff66,32:0x1005ff70,33:0xff65,56:0x1005ff71,
          58:0x1005ff72,79:0x1005ff73,80:0x1005ff74,102:0xff68,104:0x1005ff75}
assert expected.keys()<=rows.keys() and rows[74][0]==0xff20 and rows[125][0]==0xff6a
with tempfile.TemporaryDirectory() as d:
    src='#include "sunkeys251.h"\n#include <assert.h>\nint main(void){\n'
    for k,v in rows.items():
        src+=f'assert(sun251_key({v[0]},{(v+[0,0])[2]})=={expected.get(k,v[0])});\n'
    src+='assert(sun251_key(0xffc8,0)==0xffc8);assert(sun251_key(0xff69,0)==0xff1b);return 0;}'
    sp.run(['cc','-I.','-x','c','-','-o',d+'/test'],input=src,text=True,check=True)
    sp.run([d+'/test'],check=True)
print(len(rows),'mapped keys verified')
