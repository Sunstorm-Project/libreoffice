#!/bin/bash
set -eu
# Invoked inside the unpacked nss/nss source, before any recursive make.
test -f ../nspr/configure
sed -i '/^NSPR_CONFIGURE_OPTS += --enable-win32-target=WIN95/d' Makefile
sed -i 's/USE_B_DIRECT=1/USE_B_DIRECT=/g;s/CPU_ARCH=`uname -p`/CPU_ARCH=sparc/g' ../nspr/configure
# now and nsinstall execute on the build machine.
f=../nspr/config/Makefile.in
grep -q 'override CC := gcc' "$f" || cat >>"$f" <<'MAKE'

override CC := gcc
override CFLAGS := -O2
override XCFLAGS :=
override LDFLAGS :=
override XLDOPTS :=
override OS_CFLAGS :=
override OS_LDFLAGS :=
override DEFINES :=
override INCLUDES :=
MAKE
# Use the sysroot's resolver interface, including the address layout and flag values.
f=../nspr/pr/include/md/_solaris.h
sed -i '/^struct addrinfo {$/,/^};$/d; /^#define AI_CANONNAME /d; /^#define AI_ADDRCONFIG /d' "$f"
# Build the portable atomic implementation without the optional V8+ filter.
sed -i 's/ifeq ($(CPU_ARCH),sparc)/ifeq ($(CPU_ARCH),sparcv9only)/g' ../nspr/pr/src/md/unix/Makefile.in
sed -i '/DSO_LDOPTS.*ULTRASPARC_LIBRARY/d' ../nspr/pr/src/Makefile.in
# Keep Solaris link flags but use portable freebl3 on V7, including loader selection.
if ! grep -q SST_PORTABLE_FREEBL lib/freebl/Makefile; then
 sed -i '/^# Sun.s WorkShop defines v8/i ifndef SST_PORTABLE_FREEBL' lib/freebl/Makefile
 sed -i '/^endif # target == SunO/i endif # SST_PORTABLE_FREEBL' lib/freebl/Makefile
 sed -i '/^ifndef SST_PORTABLE_FREEBL/i SST_PORTABLE_FREEBL := 1' lib/freebl/Makefile
fi
sed -i 's/^#if defined(SOLARIS) \&\& defined(__sparc)$/#if defined(SOLARIS) \&\& defined(__sparc) \&\& defined(__sparcv9)/' lib/freebl/blname.c
f=lib/freebl/verified/internal/Hacl_Bignum_Base.h
grep -q '<alloca.h>' "$f" || sed -i '1i #include <alloca.h>' "$f"
