cat >link.py <<'PY'
from pathlib import Path
import os
where=Path(os.environ['trial'])/os.environ['MODE']
where.mkdir(exist_ok=True)
src=Path('merge251.py').read_text()
src=src.replace("out=root/'stock251'",'out=P('+repr(str(where))+')')
src=src.replace("m/'stock251.list'","out/'stock251.list'")
src=src[:src.index("if os.getenv('SST251_MAP'):\n    sp.run")]
src=src.replace('cmd=[*flags,','''pairs={}
if os.environ['MODE']!='control':
    for key,name in [('SST251_HB','libharfbuzz.a'),('SST251_HB_SUBSET','libharfbuzz-subset.a')]:
        if os.getenv(key):
            replacement=P(os.environ[key])
            assert replacement.is_absolute() and replacement.is_file() and replacement.name==name
            old,=[p for p in archives if p.name==name]
            archives=list(archives)
            archives[archives.index(old)]=replacement
    if os.getenv('SST251_PDF_PROFILE')=='1':
        color,=[p for p in outside if p.name=='liblcms2.so.2']
        outside.remove(color)
    rows=(out.parent/'changes.tsv').read_text().splitlines()
    pairs=dict(line.split() for line in rows)
    assert len(rows)==len(pairs) and all(P(p).is_file() for p in pairs.values())
    replaced=set()
    for n in members:
        inputs=liblists[n].read_text().split()
        if not pairs.keys() & set(inputs):continue
        replaced.update(set(inputs)&pairs.keys())
        liblists[n]=out/(n+'.list')
        liblists[n].write_text(' '.join(pairs.get(i,i) for i in inputs)+'\\n')
    assert replaced==pairs.keys(),pairs.keys()-replaced
cmd=[*flags,''')
src=src.replace('if gc251:cmd.insert','''if pairs:
    if os.environ['MODE']=='limited':
        extras=(out.parent/'extra').read_text()
        assert version.parent==out
        version.write_text(version.read_text().replace('{ local:', '{ local:\\n'+extras))
    text=order.read_text()
    for old,new in pairs.items(): text=text.replace(old+'(',new+'(')
    fragment=out.parent/'executed.ld'
    if fragment.exists():
        first='.text : {'
        assert text.startswith(first)
        sections=fragment.read_text()
        for old,new in pairs.items(): sections=sections.replace(old+'(',new+'(')
        text=text.replace(first,first+chr(10)+sections,1)
    data_order=out.parent/'immutable.ld'
    if os.getenv('SST251_DATA_ORDER')=='1':
        text+=chr(10)+data_order.read_text()
    order.write_text(text)
if gc251:cmd.insert''')
if os.environ['MODE']!='control' and os.getenv('SST251_LINGU_DIR'):
    directory=Path(os.environ['SST251_LINGU_DIR'])
    assert directory.is_absolute() and (directory/'objects.list').is_file()
    for original,suffix in [("m/'lingu-demand/objects.list'", "/'objects.list'"),
                            ("m/'lingu-demand'/unit", "/unit")]:
        assert src.count(original)==1
        src=src.replace(original,'P('+repr(str(directory))+')'+suffix)
exec(src,{})
PY
cat >audit.py <<'PY'
import subprocess as sp,re
from pathlib import Path
def inspect(v):
 p=v+'/stripped.so'
 def read(flag):return sp.check_output(['readelf','-W',flag,p],text=True)
 d={};u=set()
 for l in read('--dyn-syms').splitlines():
  a=l.split()
  if len(a)<8 or a[4]=='LOCAL' or not a[0][:-1].isdigit():continue
  if a[6]=='UND':u.add(a[7])
  else:d[a[7]]=(a[3:6],a[2] if a[3]=='OBJECT' else '-')
 print(v,len(d),len(u),read('-r').count('R_SPARC_'))
 return d,u,re.findall(r'\((?:SONAME|NEEDED)\).*?\[(.*?)\]',read('-d'))

import os,sys
a,b,c=inspect('control')
d,e,f=inspect(sys.argv[1])
if os.getenv('SST251_PDF_PROFILE')=='1':
    names={'cmsCreate_sRGBProfile','cmsSetProfileVersion','cmsSaveProfileToMem','cmsCloseProfile'}
    assert names <= b and c.count('liblcms2.so.2')==1
    b-=names
    c.remove('liblcms2.so.2')
assert b==e, ('removed imports', sorted(b-e), 'added imports', sorted(e-b))
assert c==f, ('library dependencies', c, f)
assert a.keys()<=d.keys(), ('removed exports', sorted(a.keys()-d.keys()))
assert all(a[n]==d[n] for n in a)
if sys.argv[1]=='limited':
    assert a==d
else:
    names=sorted(d.keys()-a.keys())
    assert all(d[n][0][1]=='WEAK' and re.fullmatch(r'_Z[A-Za-z0-9_]+',n) for n in names)
    Path('extra').write_text(''.join('  '+n+';\n' for n in names))
PY
export PYTHONPATH=/out/media251
for MODE in control trial limited; do
 export MODE
 target=$trial/$MODE
 (cd /out/media251
  env STOCK251=1 FACE251=1 MONTH251=1 MOTIF_BUILDER251=1 DIALOG251=1 LINGU_DEMAND251=1 SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 python3 "$trial/link.py")
 sparc-sun-solaris2.7-strip --strip-unneeded -o "$target/stripped.so" "$target/libsofficeapp.so"
 sha256sum "$target/stripped.so"
 if test "$MODE" = control; then
   cmp "$target/stripped.so" /out/media251/stock251.so
 else
   python3 audit.py "$MODE"
 fi
done
