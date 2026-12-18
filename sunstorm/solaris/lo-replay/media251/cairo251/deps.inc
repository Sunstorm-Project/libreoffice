rel251(){
    local soname=$1
    shift
    "$cc" "${link[@]}" "${begin[@]}" -Wl,-soname,"$soname" -o "$soname" "$@" -Wl,--start-group -lm -lpthread "$c/libsolcompat.so.1" -lsocket -lnsl -lthread -lc -lgcc -Wl,--end-group "${end[@]}"
}
rel251 liblcms2.so.2 "$t"/lcms2/src/.libs/*.o
b=$t/pixman/builddir
read -ra objs <<<"$(sed -n 's/^build pixman\/libpixman-1.so.0.46.4: c_LINKER //p' "$b/build.ninja"|cut -d'|' -f1)"
test "${#objs[@]}" -gt 10
rel251 libpixman-1.so.0 "${objs[@]/#/$b/}"
rel251 libfontconfig-lo.so.1.16.1 "$t"/fontconfig/src/.libs/*.o "$t/freetype/instdir/lib/libfreetype.a" "$w/LinkTarget/StaticLibrary/libexpat.a" "$w/LinkTarget/StaticLibrary/libzlib.a"
