#!/bin/bash
set -eu
cd /out/media251
for sub in native locks files chars mutex ximage prng; do
 bash "$sub/build.sh"
done
for script in compat-build combined cpp-link sal251 uno251; do
 bash "$script.sh"
done
cp ximage/{ximage-test,libx251.so} prng/{prngd,prngcheck,start-prng.sh,prngd.conf} combined/
sha256sum combined/* >combined.sha256
