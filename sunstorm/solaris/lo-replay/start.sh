#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
container=${LO_CONTAINER:-sst-lo-full-1215}
rev=bed95d99799e0a4b443f92f450857bdbc593b28c
docker run -d --name "$container" --network none -e SST_SOLARIS7=yes -e PATH=/opt/cross/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin -v sst-lo-1215-sdk-bccdc4:/sdk:ro -v "$PWD:/out" -v "$PWD/../lo-first:/base:ro" -w /tmp/check sst-lo-host:tools1215 sleep infinity
docker exec "$container" bash -ec 'mkdir /src; cp -a /sdk/cross /sdk/sysroot-build /opt/'
git -C ../../repos/libreoffice archive "$rev" | docker exec -i "$container" tar xf - -C /src
docker exec "$container" bash -ec 'cd /src; patch -p1 </base/solaris7.patch; mkdir -p external/tarballs; cp /base/tarballs/* external/tarballs/; cd /tmp/check; tar xf /base/gbuild.tar; du -sh /src'
docker exec "$container" sed -i "s|git log -1 --format=%H|echo $rev|g" /src/instsetoo_native/CustomTarget_setup.mk
