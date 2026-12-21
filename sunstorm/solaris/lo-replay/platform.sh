set -eu
f=/src/solenv/gbuild/platform/solaris.mk
grep -q gb_Library_PLAINEXT_FOR_BUILD "$f" || sed -i '/^gb_Library_PLAINEXT := .so$/a gb_Library_PLAINEXT_FOR_BUILD := .so' "$f"
grep -q 'gb_CFLAGS += -D__EXTENSIONS__' "$f" || sed -i '/^gb_LinkTarget_CFLAGS :=/i gb_CFLAGS += -D__EXTENSIONS__ -std=gnu17' "$f"
# Keep the target link search and C++ runtime in one place. This path
# is for the cross-linker only and must not become a runtime search path.
flags='-Wl$(COMMA)-rpath-link$(COMMA)$(INSTDIR)/program:/opt/sysroot-build/opt/sst/lib -lstdc++ -Wl$(COMMA)--no-as-needed'
if ! grep -Fq -- "$flags" "$f"; then
    if grep -q 'rpath-link' "$f" || ! grep -Fq -- '-Wl$(COMMA)--no-as-needed' "$f"; then
        echo "Unexpected Solaris link flags in $f" >&2
        exit 1
    fi
    sed -i "s@-Wl\$(COMMA)--no-as-needed@$flags@" "$f"
fi
test "$(grep -Fc -- "$flags" "$f")" -eq 1
f=/src/include/sal/config.h
grep -q '<alloca.h>' "$f" || sed -i '1i #if defined(SST_SOLARIS7)\n#include <alloca.h>\n#endif' "$f"
# GCC asks for libssp when linking with -fstack-protector-strong.
# The Sunstorm runtime exports the guard and failure handler.
for lib in ssp ssp_nonshared; do
 path=/opt/sysroot-build/usr/lib/lib$lib.a
 test -e "$path" || echo 'INPUT ( -lsolcompat )' >"$path"
done
