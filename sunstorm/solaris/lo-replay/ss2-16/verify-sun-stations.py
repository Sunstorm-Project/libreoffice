"""Check the actual local SS2 Mach-O executable and captured Xsun keymap."""
from pathlib import Path
import re,struct,subprocess
root=Path(__file__).resolve().parents[3]
exe=root/'work/ss2-lab/qemu-system-sparc-ss2'
src=(root/'repos/sparchw/sparc_input.c').read_text()
num=int(re.search(r'#define SPARC_KBD_KS_NUM_LOCK\s+(0x\w+)',src)[1],16)
b=exe.read_bytes()
symbols={v[2]:int(v[0],16) for line in subprocess.check_output(['nm',exe],text=True).splitlines() if len(v:=line.split())==3 and v[1]=='s'}
# This build has zero-based file offsets and chained pointer fixups.
assert b[:4]==bytes.fromhex('cffaedfe')
def offset(name):return symbols['_'+name]-0x100000000
def word(a):return struct.unpack_from('<I',b,a)[0]
table=offset('QKeyCode_lookup')
names=word(table)
size=word(table+16)
assert 100<size<512 and size==word(offset('qemu_input_map_qcode_to_sun_len'))
codes=struct.unpack_from('<%dH'%size,b,offset('qemu_input_map_qcode_to_sun'))
keys={}
for i,c in enumerate(codes):
    p=word(names+8*i)
    keys[b[p:p+64].split(b'\0')[0].decode()]=c
assert keys['num_lock']==num
rows={int(l.split()[0]):l for l in Path(__file__).with_name('xsun-keymap.txt').read_text().splitlines() if re.match(r'^\s*\d+\s+',l)}
for name,label in [('num_lock','Num_Lock'),('alt','Alt_L'),('f','F'),('f10','F10'),('props','SunProps'),('compose','Multi_key')]:
    station=keys[name]
    assert '('+label+')' in rows[station+7]
    print(name,station,station+7,label)
