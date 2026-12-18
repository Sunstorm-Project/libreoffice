"""Generate C locale tables and check each against the Solaris 7 SPARC SDK."""
from pathlib import Path
import struct, subprocess, re
def mask(n):
    if n<0 or n>127:return 0
    if n==9:return 0x68
    if n in range(10,14):return 0x28
    if n<32 or n==127:return 0x20
    if n==32:return 0x8048
    if 48<=n<=57:return 0xa084
    if 65<=n<=90:return 0xe001 | (128 if n<=70 else 0)
    if 97<=n<=122:return 0xe002 | (128 if n<=102 else 0)
    return 0xa010
lib='/opt/sysroot-build/usr/lib/libc.so.1'
raw=Path(lib).read_bytes()
def read(*options):return subprocess.check_output(['readelf',*options,lib],text=True)
symbols=read('--dyn-syms','-W')
relocs=read('-rW')
sections=read('-WS')
ro,offset,length=[int(i,16) for i in re.search(r'\.rodata\s+PROGBITS\s+(\w+)\s+(\w+)\s+(\w+)',sections).groups()]
out=[]
for name,fn,typ in [('ctype_mask',mask,'unsigned int'),('trans_lower',lambda n:n+32 if 65<=n<=90 else n,'int'),('trans_upper',lambda n:n-32 if 97<=n<=122 else n,'int')]:
    values=[fn(i) for i in range(-1,256)]
    addr=re.search(r'\d+: (\w+)\s+4 OBJECT.* __'+name+r'$',symbols,re.M)[1]
    target=int(re.search('^'+addr+r'\s+\w+ R_SPARC_RELATIVE\s+([0-9a-f]+)$',relocs,re.M)[1],16)
    assert target-4>=ro and target+1024<=ro+length
    assert list(struct.unpack_from('>257i',raw,target-4-ro+offset))==values
    out.append('static '+typ+' '+name+'[257]={'+','.join(map(str,values))+'};')
    out.append(typ+' *__'+name+'='+name+'+1;')
    print(name,'verified EOF and 256 entries')
Path('tables.inc').write_text('\n'.join(out)+'\n')
