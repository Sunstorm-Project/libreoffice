#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
image=sha256:02fd3bb9a8600e4facc87eea6bec977c92912b63e5645e6d0da055df160874ea
vol=sst-lo-baseline-743
sdk=sst-lo-1215-sdk-bccdc4
docker volume inspect "$vol" "$sdk" >/dev/null
opts=(--rm --name sst-lo-local251 --network none --read-only
      -v "$sdk:/sdk:ro" -v "$vol:/seed:ro" -v sst-lo-cache-743:/build
      -v sst-lo-stage-743:/tmp/desktop251-local
      -e BASELINE=87b40a7a9305d777d1b776909c8dd3f1cf8ad6272905bcc86ac3b7ebf042cc60)
for dir in opt src tmp out; do
    opts+=(--mount "type=volume,source=$vol,target=/$dir,volume-subpath=$dir,readonly")
done
check='set -euo pipefail
cd /seed
export TMPDIR=/build
test "$(sha256sum SHA256SUMS LINKS | sha256sum | cut -d" " -f1)" = "$BASELINE"'
case ${1:-build} in
    build) cmd=$(cat "$here/build.sh");;
    verify) cmd='sha256sum --quiet --strict -c SHA256SUMS
find src opt out tmp -type l -printf "%p -> %l\n" | LC_ALL=C sort | cmp LINKS -
find src opt out tmp -type f | LC_ALL=C sort | cmp - <(cut -c67- SHA256SUMS)';;
    *) exit 2;;
esac
docker run -i "${opts[@]}" "$image" bash -ec "$check
$cmd"
