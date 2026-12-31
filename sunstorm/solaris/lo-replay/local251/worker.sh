#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
image=sha256:02fd3bb9a8600e4facc87eea6bec977c92912b63e5645e6d0da055df160874ea
vol=sst-lo-baseline-743
sdk=sst-lo-1215-sdk-bccdc4
docker volume inspect "$vol" "$sdk" >/dev/null
opts=(--rm --network none --read-only
      -v "$sdk:/sdk:ro" -v "$vol:/seed:ro"
      -e BASELINE=87b40a7a9305d777d1b776909c8dd3f1cf8ad6272905bcc86ac3b7ebf042cc60)
dirs=(opt src)
if [[ ${1:-build} == full || ${1:-build} == placement ]]; then
    [[ $2 =~ ^[0-9a-f]{64}$ ]]
    docker volume inspect sst-lo-inputs-743 >/dev/null
    opts+=(--name sst-lo-core251 -v /tmp -v /build -v /out -v sst-lo-inputs-743:/inputs:ro -e "KIT_SHA256=$2")
    if [[ $1 == placement ]]; then opts+=(-e PLACEMENT_ONLY=1); fi
    roots=$(docker run --rm --network none -v "$vol:/seed:ro" "$image" ls /seed/tmp)
    for name in $roots; do
        case "$name" in check|desktop251-local|motif743.e9ngZvlA) continue;; esac
        dirs+=("tmp/$name")
    done
else
    opts+=(--name sst-lo-local251 -v sst-lo-cache-743:/build -v sst-lo-stage-743:/tmp/desktop251-local)
    dirs+=(tmp out)
fi
for dir in "${dirs[@]}"; do
    opts+=(--mount "type=volume,source=$vol,target=/$dir,volume-subpath=$dir,readonly")
done
check='set -euo pipefail
cd /seed
export TMPDIR=/build
test "$(sha256sum SHA256SUMS LINKS | sha256sum | cut -d" " -f1)" = "$BASELINE"'
case ${1:-build} in
    full|placement) cmd=$(cat "$here/full.sh");;
    build) cmd=$(cat "$here/build.sh");;
    verify) cmd='sha256sum --quiet --strict -c SHA256SUMS
find src opt out tmp -type l -printf "%p -> %l\n" | LC_ALL=C sort | cmp LINKS -
find src opt out tmp -type f | LC_ALL=C sort | cmp - <(cut -c67- SHA256SUMS)';;
    *) exit 2;;
esac
docker run -i "${opts[@]}" "$image" bash -ec "$check
$cmd"
