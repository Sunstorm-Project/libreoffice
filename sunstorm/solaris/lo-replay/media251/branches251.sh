#!/bin/bash
# Private incremental build on the existing keys-demand configuration objects.
set -eu
cd /out/media251
src=/tmp/desktop251-local/keys-demand
dir=/tmp/branches251
mkdir -p "$dir"
cp branches251.py "$dir/"
cp "$src"/{components.cxx,*.hxx} "$dir/"
python3 "$dir/branches251.py" generate "$dir"
bash "$src/compile" "$dir/components.o"
SST251_LOCAL_CALLS=1 STRICT=1 python3 - <<'PY'
import desktop251 as d
from pathlib import Path
name='libconfigmgrlo.so'
out=Path('/tmp/branches251')
s=(d.m/'keys-demand251.list').read_text()
obj='/tmp/desktop251-local/keys-demand/components.o'
assert s.count(obj)==1
d.liblists[name]=out/'objects.list'
d.liblists[name].write_text(s.replace(obj,str(out/'components.o')))
if d.link(name,out):
 print((d.logs/name).read_text()[-1200:])
 raise SystemExit(1)
PY
sparc-sun-solaris2.7-strip --strip-unneeded "$dir/libconfigmgrlo.so"
for f in "$src/libconfigmgrlo.so" "$dir/libconfigmgrlo.so"; do readelf -d "$f"|grep -E 'NEEDED|SONAME' >"$dir/$(basename $(dirname "$f")).deps"; done
diff "$dir/keys-demand.deps" "$dir/branches251.deps"
ls -l "$dir/libconfigmgrlo.so"
