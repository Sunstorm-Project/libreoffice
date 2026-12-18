from pathlib import Path
import re, subprocess,collections
for base in ('desktop251','desktop251-local'):
    d=Path('/tmp',base,'lib')
    seen=set()
    counts=collections.Counter()
    def visit(n):
        p=d/n
        if n in seen or not p.is_file():return
        seen.add(n)
        v=subprocess.check_output(['readelf','-d',p],text=True)
        for k,size in re.findall(r'\((RELASZ|PLTRELSZ|STRSZ|RELACOUNT)\)\s+(\d+)',v):
            counts[k]+=int(size)
        for dep in re.findall(r'NEEDED.*?\[(.*?)\]',v):visit(dep)
    for name in ('libsofficeapp.so','libvclplug_genlo.so','libswlo.so'): visit(name)
    print(base,len(seen),'PLT',counts['PLTRELSZ']//12,'other rela',counts['RELASZ']//12,'relative',counts['RELACOUNT'],'dynstr',counts['STRSZ'])
