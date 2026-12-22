#!/bin/bash
# Called from native-ui251.sh after initializing flags and native lists.
python3 png-demand251.py "${1:-/src}"
pngflags=("-I$t/libpng" "-I$t/zlib")
ui_flags_for PngImageWriter
sparc-sun-solaris2.7-g++ "${ui_flags[@]}" -c PngImageWriter251.cxx -o PngImageWriter251.o
sparc-sun-solaris2.7-g++ "${flags[@]}" "${pngflags[@]}" -fno-exceptions -fno-rtti -c png-provider251.cxx -o png-provider251.o
ccpng=sparc-sun-solaris2.7-gcc
# The stock png.o also references the simplified writer. Split sections so
# the core can discard the entire writer graph after the adapter changes.
mkdir -p png-objects251
pngobjs=()
readobjs=()
# Neither half uses the simplified write API. Without this opt-out the
# common png_image_free refers to the writer even in non-GC links.
printf '%s\n' '#undef PNG_SIMPLIFIED_WRITE_SUPPORTED' >png-objects251/pngusr.h
for object in $(cat "$w/LinkTarget/StaticLibrary/liblibpng.a.objectlist"); do
    case "$object" in
        "$w"/GenCObject/UnpackedTarball/libpng/png*.o) ;;
        *) echo "Unexpected libpng object: $object" >&2; exit 1 ;;
    esac
    unit=${object##*/}
    "$ccpng" -mcpu=v7 -mtune=cypress -Os -fPIC -fvisibility=hidden -ffunction-sections -fdata-sections \
        -fstack-protector-strong -D_FILE_OFFSET_BITS=64 -D_REENTRANT -D__EXTENSIONS__ \
        -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -DNDEBUG -DZLIB_CONST \
        -DPNG_USER_CONFIG -Ipng-objects251 "${pngflags[@]}" -c "$t/libpng/${unit%.o}.c" -o "png-objects251/$unit"
    pngobjs+=("png-objects251/$unit")
    case "$unit" in
        pngw*.o) ;;
        *) readobjs+=("png-objects251/$unit") ;;
    esac
done
sparc-sun-solaris2.7-ar rcs png-objects251/new.a "${pngobjs[@]}"
mv png-objects251/new.a libpng251.a
sparc-sun-solaris2.7-ar rcs png-objects251/read.a "${readobjs[@]}"
mv png-objects251/read.a libpngread251.a
echo '{ global: sunstorm_png_write_v1; local: *; };' >png-provider251.map
"$ccpng" -mcpu=v7 -nostdlib -shared -Wl,-soname,libsstpngwrite.so,-z,defs,-z,text,--gc-sections,--version-script=png-provider251.map \
    "$("$ccpng" -print-file-name=crti.o)" png-provider251.o \
    libpng251.a "$w/LinkTarget/StaticLibrary/libzlib.a" \
    /tmp/desktop251-local/lib/libsolcompat.so.1 -L/tmp/lo-sdk251/usr/lib -lm -lc -lgcc \
    "$("$ccpng" -print-file-name=crtn.o)" -o libsstpngwrite.so
sparc-sun-solaris2.7-strip --strip-unneeded libsstpngwrite.so
