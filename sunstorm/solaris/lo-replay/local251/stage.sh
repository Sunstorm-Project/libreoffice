#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
root=$1
tmp=$2
a="$root/work/lo-assembly"
runs="$root/work/lo-runs"
kit="$a/kit138"
bundle=${3:-"$runs/motif743/bundle"}
r="$tmp/received"
export SST251_UI_SOURCE="$root/repos/libreoffice" SST251_ADAPTERS_ONLY=1
cd "$(dirname "$0")/../media251"
python3 -IB check-suite-stage251.py
cp -cR "$a/inputs508" "$tmp/inputs508"
ln -s "$a/inputs508.sha256" "$a/toolchain" "$runs/assembly/plain508" "$runs/assembly/build508" "$tmp/"
python3 -IB startup-batch251.py combined "$r/startup" "$tmp/inputs508" "$tmp/inputs" "$r/editors" "$r/panel"
python3 -IB suite-stage251.py "$kit" "$r" "$tmp/inputs" "$tmp/suite" "$runs/prngd-trial" "$bundle"
prog="$tmp/suite/final/tree/libreoffice/program"
python3 -IB check-provider-boundaries251.py "$prog"
python3 -IB check-service-bootstrap251.py "$prog"
python3 -IB ../ss2-16/check-provider-libraries251.py
python3 -IB - "$a/suite742" "$tmp/suite" <<'PY'
from pathlib import Path
import runpy
import sys

audit = runpy.run_path('suite-stage251.py')['audit']
def files(pkg):
    audit['manifest'](pkg)
    return {name: h for h, name in [line.split('  ',1) for line in (pkg/'SHA256SUMS').read_text().splitlines()]}

for tag in ('plain','preclass','shared','final'):
    old, new = [files(Path(p)/tag) for p in sys.argv[1:]]
    changed = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
    if changed != {'libreoffice/program/libvclplug_genlo.so'}:
        raise ValueError((tag, sorted(changed)))
    print(tag, len(new), 'files, only native plugin changed')
PY
