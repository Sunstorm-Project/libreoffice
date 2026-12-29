# SPDX-License-Identifier: MPL-2.0
# The profiled pair and the placement diagnostics share the same SPARC ABI.
source "$recipe/mutex/wrappers.sh"
cc=sparc-sun-solaris2.7-gcc
cxx=sparc-sun-solaris2.7-g++
shared=(-mcpu=v7 -nostdlib -Wl,-z,defs,-z,text,--eh-frame-hdr)
crt() { "$cc" -print-file-name="$1.o"; }

desktop_entry() {
    local dir=$1
    local common=(-mcpu=v7 -Os -fPIC -Wall -Wextra -Werror)
    "$cc" "${common[@]}" -DSST251_RESIDENT_CORE -nostdinc -isystem "$("$cc" -print-file-name=include)" \
        -isystem "$u/include" -c "$recipe/entry251.c" -o "$dir/entry.o"
}

desktop_adapter() {
    local dir=$1 src
    local common=(-mcpu=v7 -Os -fPIC -Wall -Wextra -Werror)
    desktop_entry "$dir"
    for src in bind dispatch; do
        "$cxx" "${common[@]}" -std=c++17 -c "$dir/$src.cxx" -o "$dir/$src.o"
    done
    "$cc" "${shared[@]}" -shared -Wl,-soname,libsofficeapp.so \
        "$dir/dispatch.o" -o "$dir/libsofficeapp.so"
}

desktop_binary() {
    local dir=$1 exports=$2 main=$3
    shift 3
    # The per-module manager cache may outline this libstdc++ helper on
    # SPARC. Keep the private insertion operation out of both dynamic ABIs.
    local private_map="$dir/desktop-private.map"
    if [[ $(head -n 1 "$exports") != '{ local:' ]]; then
        echo "Review desktop version script: $exports" >&2
        return 1
    fi
    sed '1a\
  _ZNSt10_HashtableI*30XModuleUIConfigurationManager2*21_M_insert_unique_node*;
' "$exports" >"$private_map" || return 1
    "$cc" "${shared[@]}" -no-pie -Wl,-E,--gc-sections,--wrap=main,--wrap=soffice_main,--wrap=_Unwind_Resume \
        -Wl,-T,"$frames",--section-ordering-file="$dir/order.ld",--version-script="$private_map" \
        -L"$u/lib" -L"$u/openwin/lib" -Wl,-rpath-link,"$u/lib:$u/openwin/lib:$o" \
        "${mutex_flags[@]}" -Wl,--wrap=sem_trywait \
        "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" "${pool_args[@]}" \
        "$dir/entry.o" "$dir/bind.o" "$main" "${class_args[@]}" "@$dir/body" \
        "$dir/libsofficeapp.so" "$(crt crtend)" "$(crt crtn)" "$@"
}
