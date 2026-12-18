set -eu
cd /tmp/check
p=instdir/program
sparc-sun-solaris2.7-g++ -std=c++20 -Os -mcpu=v7 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -I/src/include -Iconfig_host -DLIBO_INTERNAL_ONLY -Iworkdir/UnoApiHeadersTarget/udkapi/normal -Iworkdir/UnoApiHeadersTarget/offapi/normal -Iworkdir/UnpackedTarball/boost /out/stages/stream-check.cxx -L$p -Wl,-rpath-link,$p:/opt/sysroot-build/opt/sst/lib -lcomphelper -l:libuno_cppuhelpergcc3.so.3 -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -lthread -ldl -Wl,--export-dynamic -o /out/stages/stream-check
