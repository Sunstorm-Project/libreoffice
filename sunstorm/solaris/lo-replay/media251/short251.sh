#!/bin/bash
# Requires the same stock251 inputs as the private SS2 baseline.
set -eu
mkdir -p /tmp/shape39
cp /out/media251/short251.{py,hxx} /tmp/shape39/
source <(head -8 /out/media251/native-ui251.sh); cd /tmp/shape39; python3 short251.py; sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/source/gdi -I"$t/graphite/include" -c CommonSalLayout.cxx -o short251.o; ls -lh short251.o
cd /out/media251
dir=/tmp/shape39
python3 - <<'PY'
from pathlib import Path
s=Path('merge251.py').read_text()
s=s.replace("out=root/'stock251'", "out=P('/tmp/shape39')")
s=s.replace("m/'stock251.list'", "out/'stock251.list'")
assert s.count("out=P('/tmp/shape39')")==1
a='cmd=[*flags,'
assert s.count(a)==1 and "out=P('/tmp/shape39')" in s
s=s.replace(a,"""assert out == P('/tmp/shape39')
path=liblists['libvcllo.so']
assert path.parent==out
text=path.read_text()
old='/tmp/check/workdir/CxxObject/vcl/source/gdi/CommonSalLayout.o'
assert text.count(old)==1
path.write_text(text.replace(old,str(out/'short251.o')))
"""+a)
s=s.replace("if gc251:cmd.insert", "order.write_text(order.read_text().replace(old+'(.text)',str(out/'short251.o')+'(.text)'))\nif gc251:cmd.insert")
Path('/tmp/shape39/merge.py').write_text(s.split("if os.getenv('SST251_MAP'):\n    sp.run")[0])
PY
export PYTHONPATH=/out/media251
STOCK251=1 FACE251=1 MONTH251=1 bash -c "$(sed -n '/^MOTIF_BUILDER251=/s@python3 merge251.py@python3 /tmp/shape39/merge.py@p' motif-builder251.sh)"
sparc-sun-solaris2.7-strip --strip-unneeded "$dir/libsofficeapp.so"
abi() {
 readelf -d "$1" | grep -E 'NEEDED|SONAME'
 sparc-sun-solaris2.7-nm -D --defined-only "$1" | awk '{print $2,$3}' | LC_ALL=C sort
}
diff <(abi stock251.so) <(abi "$dir/libsofficeapp.so")
sha256sum "$dir/libsofficeapp.so"
