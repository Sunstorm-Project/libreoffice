import re,subprocess as s
from pathlib import Path
def tool(*args):return s.check_output(['readelf','-W',*args],text=True)
def symbols(file):
    defined={}
    undef=set()
    for line in tool('--dyn-syms',file).splitlines():
        row=line.split()
        if len(row)<8 or not row[0][:-1].isdigit():continue
        if row[6]=='UND':undef.add(row[7])
        else:defined[row[7]]=(row[3],row[4],row[5],row[2] if row[3]=='OBJECT' else None)
    return defined,undef
def deps(file):
    return re.findall(r'\((?:NEEDED|SONAME)\).*?\[(.*?)\]',tool('-d',file))
for variant in ['control','publicC','private']:
    total=0
    relocs=0
    for mod in ['uc','i18n']:
        file=Path(variant)/('libicu'+mod+'.so.78')
        before=Path('control')/file.name
        d,u=symbols(file)
        bd,bu=symbols(before)
        assert not u-bu,(file,u-bu)
        assert deps(file)==deps(before),(file,deps(file),deps(before))
        for k in d:assert d[k]==bd[k],(k,d[k],bd[k])
        for line in tool('-S',file).splitlines():
            m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+\S+\s+\S+\s+(\S+)',line)
            if m and m[1] in ('.hash','.dynsym','.dynstr','.rela.dyn','.rela.plt','.dynamic'):total+=int(m[2],16)
        relocs+=tool('-r',file).count('R_SPARC_')
    print(variant,total,relocs)
