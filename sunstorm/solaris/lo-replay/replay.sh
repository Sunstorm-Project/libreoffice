#!/bin/bash
# Fresh instance only. Requires the local SDK volume and host image from lo-first.
set -euo pipefail
prepare=no
if test "${1-}" = --prepare-only; then
    prepare=yes
    shift
fi
if test "$#" -ne 2; then
    echo "Usage: $0 [--prepare-only] LIBREOFFICE_REPO PIPELINE_REPO" >&2
    exit 2
fi
source_repo=$(cd "$1" && pwd)
pipeline=$(cd "$2" && pwd)
cd "$(dirname "$0")"
rev=bed95d99799e0a4b443f92f450857bdbc593b28c
python3 -E ../verify-source.py --build-inputs
git -C "$source_repo" cat-file -e "$rev^{commit}"
git -C "$pipeline" archive 48f64768ccaac69d2fcc59099cf3a0481bdf7407:libs/libx11compat pkgconfig sysroot-overlay >overlay.tar
mkdir -p downloads
python3 -E fetch.py $(cat archives.txt) FONT_LIBERATION
if test "$prepare" = yes; then
    echo "Build inputs ready for $rev"
    exit 0
fi

container=${LO_CONTAINER:-sst-lo-full-1215}
docker run -d --name "$container" --network none -e SST_SOLARIS7=yes -e PATH=/opt/cross/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin -v sst-lo-1215-sdk-bccdc4:/sdk:ro -v "$PWD:/out" -v "$PWD/../lo-first:/base:ro" -w /tmp/check sst-lo-host:tools1215 sleep infinity
docker exec "$container" bash -ec 'mkdir /src; cp -a /sdk/cross /sdk/sysroot-build /opt/'
git -C "$source_repo" archive "$rev" | docker exec -i "$container" tar xf - -C /src
docker exec "$container" bash -ec 'cd /src; patch --fuzz=0 -p1 </base/solaris7.patch; mkdir -p external/tarballs; cp /base/tarballs/* external/tarballs/; cd /tmp/check; tar xf /base/gbuild.tar; du -sh /src'
docker exec "$container" sed -i "s|git log -1 --format=%H|echo $rev|g" /src/instsetoo_native/CustomTarget_setup.mk
docker exec "$container" bash -ec '
while read -r name; do cp "/out/downloads/$name" /src/external/tarballs/; done < /out/names.txt
bash /out/xrender.sh
bash /out/bridge.sh
python3 /out/bridge-abi.py
python3 /out/single.py
bash /out/platform.sh
python3 /out/compat-math.py
bash /out/externals.sh
bash /out/orcus.sh
python3 /out/nss.py
python3 /out/meson-sparc.py
bash /out/palette.sh
bash /out/raptor.sh
bash /out/posix.sh
bash /out/font-export.sh
bash /out/curl-platform.sh
bash /out/apply-source.sh /src
python3 /out/icu-hook.py
python3 /out/break-port.py
bash /out/configure.sh
bash /out/make.sh gb_Side=build build-tools
bash /out/uno-retry.sh
bash /out/probe.sh
bash /out/build.sh
bash /out/verify-icu.sh
bash /out/package.sh'
