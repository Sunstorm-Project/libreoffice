set -eu
sed -i '/filter SOLARIS.*--disable-64bit-libs/d' /src/external/icu/ExternalProject_icu.mk
sed -i 's/solaris-sparcv9-cc/solaris-sparcv7-gcc no-asm/' /src/external/openssl/ExternalProject_openssl.mk
sed -i 's/NS_USE_GCC=1)/NS_USE_GCC=1 OS_TARGET=SunOS OS_RELEASE=5.7 OS_TEST=sparc BUILD_OPT=1)/;s/NSINSTALL="$(if .*nsinstall.py"/NSINSTALL="python3 $(SRCDIR)\/external\/nss\/nsinstall.py"/' /src/external/nss/ExternalProject_nss.mk
sed -i 's/EMSCRIPTEN MACOSX,/EMSCRIPTEN MACOSX SOLARIS,/' /src/external/expat/{ExternalProject,StaticLibrary}_expat.mk
sed -i '/-lXinerama/d' /src/desktop/Executable_oosplash.mk
sed -i '/#include <X11\/extensions\/Xinerama.h>/d; /int n_xinerama_screens = 1;/d; /XineramaScreenInfo\* p_screens/d; /p_screens = XineramaQueryScreens/,/XFree( p_screens );/{ /XFree( p_screens );/!d; N; d; }' /src/desktop/unx/source/splashx.c
mkdir -p /tmp/epoxy-compat
echo '/* The dispatch source includes err.h but uses only stdio. */' >/tmp/epoxy-compat/err.h
grep -q epoxy-compat /src/external/epoxy/Library_epoxy.mk || sed -i 's@-I$(gb_UnpackedTarball_workdir)/epoxy/include@-I/tmp/epoxy-compat -I$(gb_UnpackedTarball_workdir)/epoxy/include@' /src/external/epoxy/Library_epoxy.mk
sed -i 's/CFLAGS="$(CFLAGS) $(call gb_ExternalProject_get_build_flags,libtiff)/CFLAGS="$(CFLAGS) -D_FILE_OFFSET_BITS=64 $(call gb_ExternalProject_get_build_flags,libtiff)/' /src/external/libtiff/ExternalProject_libtiff.mk
# libxml2 2.15 no longer ships the libxml2.syms targeted by the old Solaris patch.
sed -i '/libxml2-global-symbols.patch/d' /src/external/libxml2/UnpackedTarball_libxml2.mk
sed -i '/^icu_CPPFLAGS:=/s|="-D|="$(if $(filter SOLARIS,$(OS)),-D__EXTENSIONS__ -include /out/icu-compat.h) -D|' /src/external/icu/ExternalProject_icu.mk
sed -i 's/solaris-sparcv7-gcc no-asm)/solaris-sparcv7-gcc no-asm -DNO_RECVMSG -DNO_RECVMMSG)/' /src/external/openssl/ExternalProject_openssl.mk
sed -i 's/$(gb_RUN_CONFIGURE) .\/configure/$(gb_RUN_CONFIGURE) .\/configure $(if $(filter SOLARIS,$(OS)),ac_cv_va_copy=C99 --with-arch=sparc)/' /src/external/fontconfig/ExternalProject_fontconfig.mk
sed -i 's/-DNO_RECVMMSG)/-DNO_RECVMMSG -D_REENTRANT)/' /src/external/openssl/ExternalProject_openssl.mk
sed -i 's/-DNO_RECVMMSG -D_REENTRANT)/-DNO_RECVMMSG -D_REENTRANT -std=gnu17)/' /src/external/openssl/ExternalProject_openssl.mk
