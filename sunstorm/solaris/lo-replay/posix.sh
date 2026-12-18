set -eu
sed -i "s/'-D_REENTRANT', '-Wno-error=implicit-int'/'-D_REENTRANT', '-D_POSIX_PTHREAD_SEMANTICS', '-Wno-error=implicit-int'/" /src/external/cairo/ExternalProject_cairo.mk
sed -i 's/CFLAGS="$(CFLAGS) $(if/CFLAGS="$(CFLAGS) -D_REENTRANT -D_POSIX_PTHREAD_SEMANTICS $(if/' /src/external/redland/ExternalProject_rasqal.mk
