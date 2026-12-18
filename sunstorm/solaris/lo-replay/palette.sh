set -eu
cd /src/external/cairo
cp /out/pseudocolor.patch cairo/sunstorm-pseudocolor.patch.1
grep -q sunstorm-pseudocolor UnpackedTarball_cairo.mk || sed -i '/disable-cairo-utilities.patch.1/a\    external/cairo/cairo/sunstorm-pseudocolor.patch.1 \\' UnpackedTarball_cairo.mk
