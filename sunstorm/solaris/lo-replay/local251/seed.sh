#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# One-time migration of the last known build. No changes to the original filesystem.
set -euo pipefail
old=sst-lo-replay-1215
image=sha256:02fd3bb9a8600e4facc87eea6bec977c92912b63e5645e6d0da055df160874ea
vol=sst-lo-baseline-743
test "$(docker inspect -f '{{.Image}} {{.State.Paused}}' "$old")" = "$image true"
test "$(docker top "$old" -eo pid,comm|awk 'NR>1{print $2}'|xargs)" = sleep
if docker volume inspect "$vol" >/dev/null 2>&1;then echo "Existing baseline $vol" >&2;exit 1;fi
docker volume create "$vol"
docker unpause "$old" >/dev/null
trap 'docker pause "$old" >/dev/null' EXIT
docker exec -i "$old" bash -se <<'SEED' | docker run --rm -i --network none -v "$vol:/seed" "$image" tar -C /seed -xpf -
set -euo pipefail
cd /
python3 - <<'PY' | tar --null --no-recursion -T - -cf -
from pathlib import Path
import os,re,sys
latest=Path('/tmp/motif743.e9ngZvlA')
paths=set()
for d in [latest/'work',latest/'kit138/current/media251']:
 for f in d.rglob('*'):
  if f.is_file() and f.suffix in ('.list','.tsv','.link','.rsp','.objectlist','.flags','.cmd','.log','.py','.sh') and f.stat().st_size<10000000:
   paths.update(re.findall(r'/tmp/[a-zA-Z0-9_-]+\.[a-zA-Z0-9]{8}(?![\w.])',f.read_text(errors='replace')))
paths.update(['/tmp/details256.wraGL03o','/tmp/live228.jhhFoqX6','/tmp/glyph283.VzzvDYNR'])
paths.discard(str(latest))
roots=['/src','/opt/cross','/opt/sysroot-build','/tmp/check','/tmp/modules57','/tmp/lo-sdk251','/tmp/desktop251-local/lib']
roots+=sorted(p for p in paths if 'XXXX' not in p and Path(p).is_dir())
media=Path('/out/media251')
roots+=[str(media/n) for n in ('combined','cairo251','icu251','external251','xml251','filters251','nss251','mutex','gen251','command-table251.inc','entry251.c','native-saldisp.o','native-saldisp.cxx','native-x11sys.o','fill251.o','sunkeys251.h')]
def add(f):
 sys.stdout.buffer.write(os.fsencode(str(f).lstrip('/'))+b'\0')
for root in roots:
 p=Path(root)
 if not p.exists():raise ValueError(root)
 print('copy',p,file=sys.stderr,flush=True)
 add(p)
 if p.is_dir() and not p.is_symlink():
  for base,dirs,files in os.walk(p,onerror=lambda e:sys.exit(str(e))):
   for name in dirs+files:
    q=Path(base)/name
    if q.is_symlink() or q.is_dir() or q.is_file():add(q)
PY
SEED
docker run --rm --network none -v "$vol:/seed" "$image" bash -eco pipefail '
cd /seed
mkdir -p tmp/desktop251-local/log
find src opt out tmp -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
find src opt out tmp -type l -printf "%p -> %l\n" | LC_ALL=C sort > LINKS
sha256sum SHA256SUMS LINKS | sha256sum'
bash "$(dirname "$0")/worker.sh" verify
