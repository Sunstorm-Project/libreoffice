#!/bin/bash
# Fresh instance only. Requires the local SDK volume and host image from lo-first.
set -euo pipefail
prepare=no
case ${1-} in
    --prepare-only) prepare=yes; shift;;
    --source-only) prepare=source; shift;;
esac
if test "$#" -ne 2; then
    echo "Usage: $0 [--prepare-only|--source-only] LIBREOFFICE_REPO PIPELINE_REPO_OR_OVERLAY" >&2
    exit 2
fi
source_repo=$(cd "$1" && pwd)
if test -f "$2"; then
    overlay=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
else
    pipeline=$(cd "$2" && pwd)
fi
cd "$(dirname "$0")"
rev=bed95d99799e0a4b443f92f450857bdbc593b28c
python3 -E ../verify-source.py --build-inputs
git -C "$source_repo" cat-file -e "$rev^{commit}"
if [[ -n "${pipeline:-}" ]]; then
    git -C "$pipeline" archive 48f64768ccaac69d2fcc59099cf3a0481bdf7407:libs/libx11compat pkgconfig sysroot-overlay >overlay.tar
elif [[ ! "$overlay" -ef overlay.tar ]]; then
    cp "$overlay" overlay.tar
fi
echo 'ca166315b71cdb645f501983dc7c14952f6bd7f0ae76cc2fced46a9d8f8352a2  overlay.tar' | shasum -a 256 -c -
mkdir -p downloads
python3 -E fetch.py $(cat archives.txt) FONT_LIBERATION
if test "$prepare" = yes; then
    echo "Build inputs ready for $rev"
    exit 0
fi

sdk=sst-lo-1215-sdk-bccdc4
docker volume inspect "$sdk" >/dev/null
image=sha256:02fd3bb9a8600e4facc87eea6bec977c92912b63e5645e6d0da055df160874ea
container=$(docker run -d --rm --name "${LO_CONTAINER:-sst-lo-clean-$$}" --network none \
    -e SST_SOLARIS7=yes -e PATH=/opt/cross/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    -v "$sdk:/sdk:ro" -v /tmp -v /src -v /out -v /base -v /opt -w /tmp/check "$image" sleep infinity)
trap 'docker rm -f "$container" >/dev/null' EXIT
trap 'exit 130' INT TERM
# Transfer only the verified files. Source, staging and object writes stay inside Linux.
export COPYFILE_DISABLE=1
awk '{print $2}' ../lo-full/recipe-baseline.sha256 | (cd ../lo-first && tar cf - -T -) |
    docker exec -i "$container" tar xf - -C /base
{
    awk '{print $2}' replay-source.sha256
    echo overlay.tar
    sed 's|^|downloads/|' names.txt
    echo downloads/liberation-fonts-ttf-2.1.5.tar.gz
} | tar cf - -T - | docker exec -i "$container" tar xf - -C /out
docker exec "$container" bash -ec 'mkdir -p /tmp/check; cp -a /sdk/cross /sdk/sysroot-build /opt/'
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
'
if test "$prepare" = source; then exit 0; fi
docker exec "$container" bash -ec '
bash /out/configure.sh
bash /out/make.sh gb_Side=build build-tools
bash /out/uno-retry.sh
bash /out/probe.sh
bash /out/build.sh
bash /out/verify-icu.sh
bash /out/package.sh'
# Validate the copy before publishing any outputs.
scratch=$(mktemp -d "$PWD/.desktop.XXXXXX")
trap 'rm -rf -- "$scratch"; docker rm -f "$container" >/dev/null' EXIT
docker exec "$container" tar cf - -C /out desktop.tar.gz desktop.tar.gz.sha256 manifest.sha256 probe |
    tar xf - -C "$scratch"
(cd "$scratch" && shasum -a 256 -c desktop.tar.gz.sha256)
for file in desktop.tar.gz desktop.tar.gz.sha256 manifest.sha256 probe; do
    if test -e "$file" || test -L "$file"; then echo "Existing output: $file" >&2; exit 1; fi
done
mv "$scratch"/* .
