#!/bin/bash
# Diagnostic objects only. Run after stock251, without another concurrent merge.
set -eu
mkdir -p /tmp/events39
cp /out/media251/events251.py /tmp/events39/
cd /out/media251
source <(head -8 native-ui251.sh)
dir=/tmp/events39
python3 "$dir/events251.py" "$dir"
sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/source/app -c "$dir/scheduler.cxx" -o "$dir/scheduler.o"
sparc-sun-solaris2.7-g++ -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DCPPUHELPER_DLLIMPLEMENTATION -I/src/cppuhelper/inc -I/src/cppuhelper/source -c "$dir/servicemanager.cxx" -o "$dir/servicemanager.o"
ls -lh "$dir"/*.o
set -eu
cd /out/media251
dir=/tmp/events39
name=libuno_cppuhelpergcc3.so.3
obj=/tmp/check/workdir/LinkTarget/Library/$name.objectlist
sed 's@/tmp/check/workdir/CxxObject/cppuhelper/source/servicemanager.o@/tmp/events39/servicemanager.o@' "$obj" >"$dir/helper.list"
grep -q /tmp/events39/servicemanager.o "$dir/helper.list"
sed -n '/^cc=/,/^done$/p' uno251.sh | sed 's/^for name in .*/for name in libuno_cppuhelpergcc3.so.3; do/; s|@workdir/LinkTarget/Library/"$name".objectlist|@/tmp/events39/helper.list|;s|-o "$o/$name"|-o "/tmp/events39/$name"|' >"$dir/link.sh"
grep -q '"/tmp/events39/$name"' "$dir/link.sh"
(cd /tmp/check && bash -eu "$dir/link.sh")
python3 - <<'PY'
from pathlib import Path
s=Path('merge251.py').read_text()
s=s.replace("out=root/'stock251'", "out=P('/tmp/events39')")
s=s.replace("m/'stock251.list'", "out/'stock251.list'")
assert s.count("out=P('/tmp/events39')")==1
a='cmd=[*flags,'
assert s.count(a)==1 and "out=P('/tmp/events39')" in s
s=s.replace(a,"""assert out == P('/tmp/events39')
path=liblists['libvcllo.so']
assert path.parent==out
text=path.read_text()
old='/tmp/check/workdir/CxxObject/vcl/source/app/scheduler.o'
assert text.count(old)==1
path.write_text(text.replace(old,str(out/'scheduler.o')))
"""+a)
s=s.replace("if gc251:cmd.insert", "order.write_text(order.read_text().replace(old+'(.text)',str(out/'scheduler.o')+'(.text)'))\nif gc251:cmd.insert")
Path('/tmp/events39/merge.py').write_text(s.split("if os.getenv('SST251_MAP'):\n    sp.run")[0])
PY
export PYTHONPATH=/out/media251
STOCK251=1 FACE251=1 MONTH251=1 bash -c "$(sed -n '/^MOTIF_BUILDER251=/s@python3 merge251.py@python3 /tmp/events39/merge.py@p' motif-builder251.sh)"
for f in "$dir/libsofficeapp.so" "$dir/$name"; do
 sparc-sun-solaris2.7-strip --strip-unneeded "$f"
 strings "$f" | grep -q SST251_EVENTS
 ls -lh "$f"
done
sparc-sun-solaris2.7-strip --strip-unneeded -o "$dir/helper-before.so" combined/libuno_cppuhelpergcc3.so.3
abi() {
    readelf -d "$1" | grep -E 'NEEDED|SONAME'
    sparc-sun-solaris2.7-nm -D --defined-only "$1" | awk '{print $2,$3}' | LC_ALL=C sort
}
diff <(abi stock251.so) <(abi "$dir/libsofficeapp.so")
diff <(abi "$dir/helper-before.so") <(abi "$dir/libuno_cppuhelpergcc3.so.3")
