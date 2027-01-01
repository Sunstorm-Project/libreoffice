#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Build commands never create, start, replace or remove containers.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mode=${1:-build}
case "$mode" in
    full|placement) [[ ${2:-} =~ ^[0-9a-f]{64}$ ]]; cmd=$(cat "$here/full.sh");;
    build) cmd=$(cat "$here/build.sh");;
    verify) cmd='sha256sum --quiet --strict -c SHA256SUMS
find src opt out tmp -type l -printf "%p -> %l\n" | LC_ALL=C sort | cmp LINKS -
find src opt out tmp -type f | LC_ALL=C sort | cmp - <(cut -c67- SHA256SUMS)';;
    *) exit 2;;
esac
# Keep stdin for the upload and stdout for the resulting archive.
id=$(docker inspect --type container sst-lo-worker251 | python3 -IB "$here/worker-id.py")
exec docker exec -i "$id" flock -n -E 75 /build/.worker251.lock bash -ec '
set -euo pipefail
cd /seed
export TMPDIR=/build
test "$(sha256sum SHA256SUMS LINKS | sha256sum | cut -d" " -f1)" = "$BASELINE"
if [[ $1 == verify ]]; then
    bash -euo pipefail -c "$3"
    exit
fi
# Only the two anonymous scratch volumes are cleared. find never follows
# the links to the immutable compiler inputs or the persistent caches.
clean() {
    cd /seed
    find /tmp /out -xdev -mindepth 1 -delete
}
trap clean EXIT
clean
python3 -IB -c "$4" "$1"
if [[ $1 == build ]]; then
    ln -s /stage /tmp/desktop251-local
    ln -s /seed/out/* /out/
else
    export KIT_SHA256=$2 PLACEMENT_ONLY=0
    if [[ $1 == placement ]]; then export PLACEMENT_ONLY=1; fi
fi
bash -ec "$3"
' worker251 "$mode" "${2:-}" "$cmd" "$(cat "$here/worker-paths.py")"
