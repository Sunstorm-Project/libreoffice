#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
cd /build
# This volume belongs exclusively to the named local worker.
clean() { rm -rf -- /build/{source,icons,bin,panel,tmp,compiler.py}; }
trap clean EXIT
clean
mkdir bin tmp
export PATH="/build/bin:/opt/cross/bin:$PATH" TMPDIR=/build/tmp
tar xf -
chmod 755 compiler.py
for cc in gcc g++; do ln -s /build/compiler.py "bin/sparc-sun-solaris2.7-$cc"; done
if [[ ! -d /tmp/desktop251-local/lib ]]; then
    cp -a /seed/tmp/desktop251-local/lib /tmp/desktop251-local/new
    mv /tmp/desktop251-local/{new,lib}
fi
probe=()
if [[ -f /build/source/clip-probe.cxx ]]; then probe=(/build/source/clip-probe.cxx); fi
python3 -IB /build/source/media251/panel-batch251.py \
    /tmp/routes502.U72diDOw/plugin/trial/linked/objects.list /build/icons \
    /tmp/share198.03ipFELS/shared/libstdc++.so.6 /tmp/font197.Gdv6WLRU/shared /build/panel "${probe[@]}" >&2
if (( ${#probe[@]} )); then
    grep -aq 'SST251_CLIP_TRACE' panel/trial/libvclplug_genlo.so
    grep -aq 'SST251_CLIP_LIVE' panel/trial/libvclplug_genlo.so
else
    ! grep -aqE 'clip251 %|SST251_CLIP_TRACE|SST251_CLIP_LIVE' panel/trial/libvclplug_genlo.so || exit 1
fi
tar cf - panel/SHA256SUMS panel/trial/libvclplug_genlo.so
