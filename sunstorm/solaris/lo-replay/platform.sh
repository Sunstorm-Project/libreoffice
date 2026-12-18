set -eu
f=/src/solenv/gbuild/platform/solaris.mk
grep -q gb_Library_PLAINEXT_FOR_BUILD "$f" || sed -i '/^gb_Library_PLAINEXT := .so$/a gb_Library_PLAINEXT_FOR_BUILD := .so' "$f"
f=/src/include/sal/config.h
grep -q '<alloca.h>' "$f" || sed -i '1i #if defined(SST_SOLARIS7)\n#include <alloca.h>\n#endif' "$f"
f=/src/solenv/gbuild/platform/solaris.mk
grep -q 'rpath-link' "$f" || sed -i 's@-Wl$(COMMA)--no-as-needed@-Wl$(COMMA)-rpath-link$(COMMA)$(INSTDIR)/program -Wl$(COMMA)--no-as-needed@' "$f"
# GCC asks for libssp when linking with -fstack-protector-strong.
# The Sunstorm runtime exports the guard and failure handler.
for lib in ssp ssp_nonshared; do
 path=/opt/sysroot-build/usr/lib/lib$lib.a
 test -e "$path" || echo 'INPUT ( -lsolcompat )' >"$path"
done
grep -q 'gb_CFLAGS += -D__EXTENSIONS__' "$f" || sed -i '/^gb_LinkTarget_CFLAGS :=/i gb_CFLAGS += -D__EXTENSIONS__ -std=gnu17' "$f"
sed -i 's@-rpath-link$(COMMA)$(INSTDIR)/program @-rpath-link$(COMMA)$(INSTDIR)/program -lstdc++ @' "$f"
