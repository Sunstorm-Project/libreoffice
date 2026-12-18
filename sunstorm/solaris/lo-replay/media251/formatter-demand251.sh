#!/bin/bash
# Private paired builds against the existing header251 Calc object list.
set -euo pipefail
cd /out/media251
source <(head -8 native-ui251.sh)
dir=$(mktemp -d /tmp/formatter251.XXXXXXXX)
echo "$dir"
export dir
case ${FORMATTER_SIZE251:-0} in
 0) opt=-O2 ;;
 1) opt=-Os ;;
 *) echo 'Expected FORMATTER_SIZE251=0 or 1' >&2; exit 2 ;;
esac
python3 - <<'PY'
from pathlib import Path
import os
out=Path(os.environ['dir'])
core=Path('/src/sc/source/core')
src=(core/'tool/interpretercontext.cxx').read_text()
group=(core/'data/formulacell.cxx').read_text()
# Verify the worker pool still prepares contexts before tasks are submitted.
start='rDocument.SetThreadedGroupCalcInProgress(true);'
guard='ScThreadedInterpreterContextGetterGuard aContextGetterGuard('
assert group.count(start)==group.count(guard)==1
assert group.index(start)<group.index(guard)<group.index('rThreadPool.pushTask(',group.index(start))
assert 'aThreadedInterpreterPool(true)' in src and 'aNonThreadedInterpreterPool(false)' in src
anchor='    pFormatter->PrepForRoMode();'
assert src.count(anchor)==1
for name in ('control','demand'):
    path=out/name
    path.mkdir()
    code=src
    if name=='demand':
        code=src.replace(anchor,'''    // Non-threaded NF methods use GetFormatTable() directly. Building
    // a worker view also initializes the global currency table.
    if (!mpDoc->IsThreadedGroupCalcInProgress())
    {
        mpFormatData = nullptr;
        mpNatNum = nullptr;
        return;
    }
'''+anchor)
    (path/'interpretercontext.cxx').write_text(code)
    objects=Path('header251.list').read_text()
    old='/tmp/check/workdir/CxxObject/sc/source/core/tool/interpretercontext.o'
    assert objects.count(old)==1
    (path/'objects.list').write_text(objects.replace(old,str(path/'interpretercontext.o')))
PY
for v in control demand; do
 sparc-sun-solaris2.7-g++ -I/src/sc/source/core/inc -I/src/sc/source/filter/inc -I/src/sc/source/ui/inc -I/src/sc/inc -I$w/SdiTarget/sc/sdi -I$w/UnoApiHeadersTarget/oovbaapi/normal -I/src/sc/source/core/tool "${flags[@]}" "$opt" -UVCL_DLLIMPLEMENTATION -DSC_DLLIMPLEMENTATION -fstack-protector-strong -fstrict-aliasing -fno-enforce-eh-specs -c "$dir/$v/interpretercontext.cxx" -o "$dir/$v/interpretercontext.o"
done
FORMULA_DEMAND251=1 HEADER251=1 python3 - <<'PY'
from pathlib import Path
import os
out=Path(os.environ['dir'])
src=Path('module-advice251.py').read_text()
old="out=d.root/stem"
obj="d.m/('header251.list' if stem=='header' else 'formula-demand251.list')"
assert src.count(old)==src.count(obj)==1
src=src[:src.index("sp.run(['tar','cf'")]
for v in ('control','demand'):
    code=src.replace(old,'out=d.P('+repr(str(out/v))+')').replace(obj,"out/'objects.list'")
    import subprocess
    subprocess.run(['python3','-c',code],check=True)
PY
sha256sum "$dir"/*/libsclo.so
if test "$opt" = -O2; then
 cmp "$dir/control/libsclo.so" /tmp/desktop251-local/header/libsclo.so
fi
