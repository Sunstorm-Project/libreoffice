#!/bin/bash
# Isolated stock251 relinks for the 16 MiB SS2 trace. Run after stock251.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
trial=$(mktemp -d /tmp/shared251.XXXXXXXX)
export trial
echo "$trial"
cd "$trial"
cat >hot <<'EOF'
vcl/source/window/window
framework/source/layoutmanager/layoutmanager
toolkit/source/awt/vclxwindow
framework/source/services/frame
tools/source/fsys/urlobj
comphelper/source/misc/configuration
unotools/source/config/configitem
vcl/source/font/font
vcl/source/outdev/map
vcl/source/outdev/text
vcl/source/gdi/region
framework/source/services/desktop
ucbhelper/source/client/content
vcl/headless/CairoCommon
sfx2/source/doc/docfile
vcl/source/window/window2
vcl/source/outdev/font
vcl/source/app/svapp
unotools/source/config/syslocaleoptions
sfx2/source/appl/workwin
sfx2/source/view/viewfrm
sfx2/source/doc/objmisc
vcl/source/outdev/outdev
vcl/source/window/paint
unotools/source/config/fontcfg
vcl/source/window/layout
vcl/source/bitmap/bitmap
EOF
if [[ ${SST251_EDIT_SIZE:-0} == 1 ]]; then
 cat "$recipes/edit-size251.list" >>hot
fi
# Extract only compile commands. Exclude recursive external builds under make -n.
args=(); while read -r f; do args+=(-W "/src/$f.cxx"); done <hot
for lib in $(cat /tmp/desktop251-local/stock251/members); do args+=(-o "/tmp/check/workdir/Headers/Library/$lib");done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build");done
bash /out/make.sh -n verbose=t "${args[@]}" Library_{fwk,tk,sfx,sofficeapp,tl,comphelper,utl,ucbhelper,svl,vcl} >log3 2>err3
python3 - <<'PY'
from pathlib import Path as P
import os,shlex,subprocess as sp,concurrent.futures as cf
w=P('/tmp/check/workdir')
lines=P('log3').read_text().splitlines()
jobs=[]
stems=P('hot').read_text().split()
assert len(stems)==len(set(stems))
for stem in stems:
 src=stem+'.cxx'
 line,=[l for l in lines if ' -c $S/'+src+' ' in l]
 a=shlex.split(line[line.index('sparc-sun-solaris2.7-g++ '):].replace('$S/','/src/').replace('$W/',str(w)+'/').replace('$B/','/tmp/check/').replace('$I/','/tmp/check/instdir/'))
 assert '-fPIC' in a and '-O2' in a and not any(i in a for i in ('&&','-MF','-MMD','-MD'))
 idx=a.index('-o')+1
 orig=w/'CxxObject'/(stem+'.o')
 assert a[idx]==str(orig) and orig.exists()
 target=P.cwd()/(stem+'.o')
 target.parent.mkdir(exist_ok=True,parents=True)
 a[idx]=str(target)
 if os.environ.get('SST251_FUNCTION_SECTIONS')=='1':
  a.append('-ffunction-sections')
 jobs.append((orig,target,a+['-Os']))
def compile(job):
 orig,target,cmd=job
 with target.with_suffix('.log').open('w') as log:
  status=sp.run(cmd,cwd='/src',stdout=log,stderr=log).returncode
 print(status,target,flush=True)
 return status
with cf.ThreadPoolExecutor(3) as pool:
 assert not any(list(pool.map(compile,jobs)))
P('changes.tsv').write_text(''.join(f'{old}\t{new}\n' for old,new,_ in jobs))
PY
if [[ -n ${SST251_MATCHED_BLOCKS:-} ]]; then
 test "${SST251_FUNCTION_SECTIONS:-0}" = 1
 python3 "$recipes/block-order251.py" "${SST251_REFERENCE_ELF:?}" \
     "$SST251_MATCHED_BLOCKS" changes.tsv >executed.ld
fi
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
    pairs=dict(line.split() for line in (out.parent/'changes.tsv').read_text().splitlines())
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
        text=text.replace(first,first+chr(10)+fragment.read_text(),1)
    order.write_text(text)
if gc251:cmd.insert''')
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

import sys
a,b,c=inspect('control')
d,e,f=inspect(sys.argv[1])
assert b==e and c==f and a.keys()<=d.keys()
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
