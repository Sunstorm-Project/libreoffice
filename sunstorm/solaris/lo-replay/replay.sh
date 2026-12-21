#!/bin/bash
# Fresh instance only. Requires the local SDK volume and host image from lo-first.
set -euo pipefail
cd "$(dirname "$0")"
container=${LO_CONTAINER:-sst-lo-full-1215}
mkdir -p downloads
python3 fetch.py $(cat archives.txt) FONT_LIBERATION
git -C ../../repos/sst-build-pipeline archive 48f64768ccaac69d2fcc59099cf3a0481bdf7407:libs/libx11compat pkgconfig sysroot-overlay >overlay.tar
bash start.sh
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
python3 /out/csv-demand.py /src
python3 /out/calc-styles.py /src
python3 /out/nss.py
python3 /out/local-only.py
python3 /out/meson-sparc.py
bash /out/palette.sh
bash /out/raptor.sh
bash /out/posix.sh
bash /out/font-export.sh
bash /out/curl-platform.sh
python3 /out/desktop-port.py
python3 /out/extension-policy.py listeners /src/linguistic/source/lngsvcmgr.cxx /src/svx/source/smarttags/SmartTagMgr.cxx
python3 /out/draw-layout.py /src
python3 /out/draw-geometry.py /src
python3 /out/sorter-prefs.py /src
python3 /out/service-storage.py /src
python3 /out/service-names.py /src
python3 /out/service-catalog.py /src
python3 /out/query-bases.py /src
python3 /out/filter-storage.py /src
python3 /out/package-demand.py /src
python3 /out/save-memory.py /src
python3 /out/package-buffers.py /src
python3 /out/config-names.py /src
python3 /out/config-storage.py /src
python3 /out/writer-web.py /src
python3 /out/writer-table-demand.py /src
python3 /out/media251/calc-breaks251.py --apply /src/sc
python3 /out/media251/view-cache251.py /src
python3 /out/cache-budget.py /src
python3 /out/font-demand.py /src
python3 /out/document-release.py /src
python3 /out/graphics-storage.py /src
python3 /out/graphic-pressure.py /src
python3 /out/xml-stream.py /src
python3 /out/xml-output.py /src
python3 /out/payload-storage.py /src
python3 /out/drawing-buffers.py /src
python3 /out/x11-only.py /src
python3 /out/embedded-cache.py /src
python3 /out/calc-paint.py /src
python3 /out/document-demand.py /src
python3 /out/operation-providers.py /src
python3 /out/depth8.py
python3 /out/draw-align.py
python3 /out/icu-hook.py
python3 /out/break-port.py
bash /out/configure.sh
bash /out/make.sh gb_Side=build build-tools
bash /out/uno-retry.sh
bash /out/probe.sh
bash /out/build.sh
bash /out/verify-icu.sh
bash /out/package.sh'
