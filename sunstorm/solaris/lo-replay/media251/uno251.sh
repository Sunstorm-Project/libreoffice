#!/bin/bash
set -eu
cd /tmp/check
python3 /out/media251/trace251.py
source /out/media251/uno-link251.inc
for name in libuno_salhelpergcc3.so.3 libuno_cppu.so.3 libuno_purpenvhelpergcc3.so.3 libstorelo.so libreglo.so libunoidllo.so libxmlreaderlo.so libuno_cppuhelpergcc3.so.3 libgcc3_uno.so libbootstraplo.so libiolo.so; do
 echo "$name"
 link_uno251 "$name" "workdir/LinkTarget/Library/$name.objectlist" "$o/$name" "${deps[0]}"
done
sed '/ sample("/d' /out/bridge-test.cxx >/tmp/lo-sdk251/bridge.cxx
sed -i '1i#include <sal/main.h>\nextern "C" int sst251_invocation(const char *);' /tmp/lo-sdk251/bridge.cxx
sed -i 's/int main() *{/int main(int argc,char **av251){ if(sst251_invocation(av251[0]))return 99; sal_detail_initialize(argc,av251);/' /tmp/lo-sdk251/bridge.cxx
sparc-sun-solaris2.7-g++ -std=c++20 -Os -mcpu=v7 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -I/out -I/src/include -Iconfig_host -Iworkdir/UnoApiHeadersTarget/udkapi/comprehensive -Iworkdir/UnoApiHeadersTarget/offapi/normal -Iworkdir/UnpackedTarball/boost -c /tmp/lo-sdk251/bridge.cxx -o /tmp/lo-sdk251/bridge.o
$cc "${link[@]}" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" /tmp/lo-sdk251/bridge.o "$o"/libuno*.so.3 "${deps[@]}" "$(crt crtend)" "$(crt crtn)" -o "$o/checkuno"

cp -L instdir/program/{unorc,services.rdb,types.rdb} "$o/"
sed '/ sample("/d' /out/ure-test.cxx >/tmp/lo-sdk251/ure.cxx
sed -i '1i#include <sal/main.h>\nextern "C" int sst251_invocation(const char *);' /tmp/lo-sdk251/ure.cxx
sed -i 's/int main() *{/int main(int argc,char **av251){ if(sst251_invocation(av251[0]))return 99; sal_detail_initialize(argc,av251);/' /tmp/lo-sdk251/ure.cxx
sed -i '/^int main/i#include "trace.inc"
 /setbuf(stdout/a diagnostic();
' /tmp/lo-sdk251/ure.cxx
sparc-sun-solaris2.7-g++ -std=c++20 -Os -mcpu=v7 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -I/out -I/src/include -Iconfig_host -Iworkdir/UnoApiHeadersTarget/udkapi/comprehensive -Iworkdir/UnoApiHeadersTarget/offapi/normal -Iworkdir/UnpackedTarball/boost -c /tmp/lo-sdk251/ure.cxx -o /tmp/lo-sdk251/ure.o
$cc "${link[@]}" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" /tmp/lo-sdk251/ure.o "$o"/libuno*.so.3 "${deps[@]}" "$(crt crtend)" "$(crt crtn)" -o "$o/uretest"
