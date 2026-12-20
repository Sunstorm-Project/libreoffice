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
libraries=(fwk tk sfx sofficeapp tl comphelper utl ucbhelper svl vcl)
if [[ ${SST251_SUITE_SIZE:-0} == 1 ]]; then
 if [[ ${SST251_EXTENSION_ONLY:-0} == 1 ]]; then
    test "${SST251_OBJECTS_ONLY:-0}" == 1
    : >hot
 fi
 if [[ -n ${SST251_COVERAGE_LIST:-} ]]; then
    test "${SST251_EXTENSION_ONLY:-0}" == 1
    test "${SST251_FUNCTION_SECTIONS:-0}" == 1
    cat "$SST251_COVERAGE_LIST" >>hot
    libraries+=(sb canvastools docmodel i18nutil lng sax sot xmlscript)
 else
    cat "$recipes/suite-size251.list" >>hot
 fi
 libraries+=(basegfx drawinglayer drawinglayercore editeng svt svx svxcore xo)
fi
if [[ ${SST251_ACCESS_CACHE:-0} == 1 ]]; then
    test "${SST251_PATH_STORAGE:-0}" == 1
fi
if [[ ${SST251_PATH_STORAGE:-0} == 1 ]]; then
    test "${SST251_OBJECTS_ONLY:-0}" == 1
    test "${SST251_FUNCTION_SECTIONS:-0}" == 1
    test "${SST251_SUITE_SIZE:-0}" == 0
    test "${SST251_EDIT_SIZE:-0}" == 0
    python3 "$recipes/path-storage251.py" /src "$trial"
    if [[ ${SST251_ACCESS_CACHE:-0} == 1 ]]; then
        python3 "$recipes/access-cache251.py" /src "$trial"
    fi
    printf '%s\n' framework/source/services/pathsettings framework/source/loadenv/loadenv unotools/source/config/pathoptions >hot
    if [[ ${SST251_ACCESS_CACHE:-0} == 1 ]]; then
        echo comphelper/source/misc/configuration >>hot
    fi
fi
if [[ ${SST251_DRAWING_DEMAND:-0} == 1 ]]; then
    test "${SST251_OBJECTS_ONLY:-0}" == 1
    test "${SST251_FUNCTION_SECTIONS:-0}" == 1
    test "${SST251_SUITE_SIZE:-0}" == 0
    test "${SST251_EDIT_SIZE:-0}" == 0
    test "${SST251_PATH_STORAGE:-0}" == 0
    python3 "$recipes/drawing-demand251.py" /src "$trial"
    echo svx/source/svdraw/svdmodel >hot
    libraries=(svxcore)
fi
# Extract only compile commands. Exclude recursive external builds under make -n.
args=(); while read -r f; do args+=(-W "/src/$f.cxx"); done <hot
for lib in $(cat /tmp/desktop251-local/stock251/members); do args+=(-o "/tmp/check/workdir/Headers/Library/$lib");done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build");done
bash /out/make.sh -n verbose=t "${args[@]}" "${libraries[@]/#/Library_}" >log3 2>err3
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
 matches=[l for l in lines if ' -c $S/'+src+' ' in l]
 assert len(matches)==1,(src,len(matches))
 line=matches[0]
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
 flags=['-Os']
 if any(os.environ.get(k)=='1' for k in ('SST251_PATH_STORAGE','SST251_DRAWING_DEMAND')):
  a[a.index('/src/'+src)]=str(P.cwd()/src)
  a.extend(['-iquote',str((P('/src')/src).parent)])
  if stem in ('unotools/source/config/pathoptions','svx/source/svdraw/svdmodel'):
   flags=[]  # Retain the suite's -O2 template exports.
 jobs.append((orig,target,a+flags))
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
# A profile can be collected while these independent objects compile.
if [[ ${SST251_OBJECTS_ONLY:-0} == 1 ]]; then
    exit 0
fi
if [[ ${SST251_SUITE_SIZE:-0} == 1 ]]; then
    test "${SST251_FUNCTION_SECTIONS:-0}" == 1
    python3 "$recipes/suite-objects251.py" "${SST251_REFERENCE_ELF:?}" "$trial"
    cp selected.tsv changes.tsv
fi
if [[ ${SST251_PDF_PROFILE:-0} == 1 ]]; then
    profile=$(bash "$recipes/pdf-profile251.sh")
    cat "$profile/changes.tsv" >>changes.tsv
fi
if [[ -n ${SST251_MATCHED_BLOCKS:-} ]]; then
 test "${SST251_FUNCTION_SECTIONS:-0}" = 1
 placement=()
 if [[ ${SST251_HB_SECTIONS:-0} == 1 ]]; then
     placement=(--archive "${SST251_HB:?}" --archive "${SST251_HB_SUBSET:?}")
 fi
 python3 "$recipes/block-order251.py" "${SST251_REFERENCE_ELF:?}" \
     "$SST251_MATCHED_BLOCKS" changes.tsv "${placement[@]}" >executed.ld
fi
source "$recipes/shared-link251.inc"
