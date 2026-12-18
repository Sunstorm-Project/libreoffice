set -eu
cd /tmp/check
p=instdir/program
mkdir -p /out/probe
sparc-sun-solaris2.7-gcc -std=gnu17 -mcpu=v7 -Os -c /out/rss.c -o /tmp/rss.o
sparc-sun-solaris2.7-g++ -mcpu=v7 -Os -std=c++20 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -DLIBO_INTERNAL_ONLY -I/src/include -Iconfig_host -Iworkdir/UnoApiHeadersTarget/udkapi/comprehensive -Iworkdir/UnpackedTarball/boost /out/bridge-test.cxx /tmp/rss.o -L$p -Wl,-rpath-link,$p -l:libuno_cppuhelpergcc3.so.3 -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -ldl -o /out/probe/checkuno
cp -L $p/lib{gcc3_uno,uno_*,reglo,storelo,unoidllo,xmlreaderlo,sal_textenclo}.so* /out/probe/
