#!/bin/bash
set -euo pipefail
p=$1/program
grep -Fx 'buildid=bed95d99799e0a4b443f92f450857bdbc593b28c' "$p/versionrc"
symbols=$(sparc-sun-solaris2.7-nm -D "$p/liborcus-0.21.so.0")
if grep -Eq ' U (deflate|inflate|crc32)' <<<"$symbols"; then echo "Unresolved orcus zlib dependencies";exit 1; fi
ctor=$(sparc-sun-solaris2.7-objdump -d --disassemble=_ZN11SvxDrawPageC2EP7SdrPage "$p/libsvxcorelo.so")
grep -q 'SvxDrawPageC2' <<<"$ctor"
if grep -Eq 'std[[:space:]].*%i5 \+ 0x18 ' <<<"$ctor"; then echo 'Review double store in SvxDrawPage';exit 1; fi
for api in cairo_image_surface_create cairo_image_surface_get_width cairo_image_surface_get_height; do
 sparc-sun-solaris2.7-nm -D "$p/libvclplug_genlo.so" | grep -E " U ${api}$"
done
echo 'Verified build revision, orcus linkage, Draw store check and X11 image surface imports'
