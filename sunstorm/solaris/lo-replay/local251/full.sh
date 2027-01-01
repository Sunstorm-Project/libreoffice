#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Paths form part of the object and link receipts. Everything writable here
# belongs to this invocation. The persistent worker clears its scratch volumes on exit.
set -euo pipefail
export PATH="/opt/cross/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
exec 3>&1 >&2
cd /inputs
echo 'e1070abee36dd4f0546a0768d9ed5155f3e889a4807e34f0d1795bed08398988  SHA256SUMS' | sha256sum -c -
sha256sum --check --strict --quiet SHA256SUMS
find tmp out -type f | LC_ALL=C sort | cmp - <(cut -c67- SHA256SUMS)
test -z "$(find tmp out -type l -print -quit)"
mkdir /tmp/motif743.e9ngZvlA
cd /tmp/motif743.e9ngZvlA
tar xf -
echo 'a83aab5b49ba3e7f5e9ed9332917fa20be75ce47e63e5a124cf48b5087e39583  members' | sha256sum -c -
cp -a /inputs/tmp/. /tmp/
cp -a /inputs/out/. /out/
ln -s /seed/out/media251/* /out/media251/
ln -s "$PWD"/kit138/current/{make.sh,trace.inc,payload-storage.py,abi251} /out/
mkdir -p /tmp/desktop251-local/stock251 /tmp/check
cp members /tmp/desktop251-local/stock251/
cp -a /seed/tmp/desktop251-local/lib /tmp/desktop251-local/
cp -a /seed/tmp/check/. /tmp/check/
diagnose() {
    local file
    for file in work/*.log providers/*.log; do
        if test -f "$file"; then
            echo "$file"
            tail -30 "$file" | cut -c1-440
        fi
    done
    find work providers -name '*.log' -type f -exec grep -EH 'No such file|Read-only file|error:|Error:|^native contract ' {} + | cut -c1-320 || true
}
trap diagnose ERR
if [[ ${PLACEMENT_ONLY:-0} == 1 ]]; then
    echo "$KIT_SHA256  kit138/SHA256SUMS" | sha256sum --check --strict
    python3 -IB kit138/current/media251/refresh-placement251.py "$PWD/kit138" "$PWD/placement"
    tar cf - placement >&3
    exit 0
fi
bash kit138/current/media251/check-native-font251.sh "$PWD/font-check"
bash replay.sh "$PWD/kit138" "$PWD/work"
python3 -IB kit138/current/media251/provider-batch251.py "$PWD/kit138" "$PWD/work" "$PWD/providers"
tar cf - work/transfer.tar providers/bundle font-check >&3
