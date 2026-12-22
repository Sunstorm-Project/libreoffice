#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Shared SPARC V7 flags for the native UI and its clients.
set -eu
cd "${ui_recipe_dir:-/out/media251}"
w=${ui_build_dir:-/tmp/check}/workdir
ui_src=${ui_source_dir:-/src}
t=$w/UnpackedTarball
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DVCL_DLLIMPLEMENTATION -DVCL_INTERNALS -D_GLIBCXX_HAS_GTHREADS
-I$t/epoxy/include -I$ui_src/include -I$ui_src/vcl/inc -I$ui_src/vcl/unx/generic/dtrans -I${ui_build_dir:-/tmp/check}/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/cairo/src -I$t/cairo/builddir/src -I$t/harfbuzz/src -I$t/freetype/include -I$t/fontconfig -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -isystem /opt/sysroot-build/usr/openwin/include)

# Keep include precedence and DLL ownership identical for the original UI,
# the sectioned controls and the desktop reconstruction.
ui_flags_for() {
    local -a first=() defs=()
    case $1 in
        motif-builder) defs=(-I$ui_src/vcl/source/app) ;;
        strict-dialog) defs=(-I$ui_src/vcl/source/window) ;;
        text-read) defs=(-I$ui_src/vcl/unx/generic/gdi) ;;
        face) ;;
        PngImageWriter) defs=(-I$t/libpng -I$t/zlib) ;;
        lngsvcmgr|spelldsp|hyphdsp)
            defs=(-UVCL_DLLIMPLEMENTATION -DLNG_DLLIMPLEMENTATION
                  -I$ui_src/linguistic/inc -I$ui_src/linguistic/source) ;;
        command-index|menubarmanager|toolbarlayoutmanager|closedispatcher|settings|Theme|colorcfg|appearance|ImplImageTree|menu|menubarwindow|brdwin|status|scrbar|themecolors)
            defs=(-I$ui_src/vcl/source/image -I$ui_src/framework/source/dispatch
                  -I$ui_src/framework/source/uielement -I$ui_src/vcl/source/control -I$ui_src/vcl/source/window
                  -I$ui_src/framework/inc -I$ui_src/framework/source/layoutmanager
                  -I$ui_src/framework/source/inc -I$ui_src/vcl/source/inc)
            case $1 in
                command-index|toolbarlayoutmanager|menubarmanager|closedispatcher)
                    first=(-I$ui_src/framework/inc)
                    defs+=(-UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION) ;;
                settings) defs+=(-I$ui_src/vcl/source/app) ;;
                Theme) defs+=(-UVCL_DLLIMPLEMENTATION -DSFX2_DLLIMPLEMENTATION -I$ui_src/sfx2/inc) ;;
                colorcfg) defs+=(-UVCL_DLLIMPLEMENTATION -DSVT_DLLIMPLEMENTATION
                                 -I$ui_src/svtools/inc -I$ui_src/svtools/source/config) ;;
                appearance)
                    first=(-I$ui_src/cui/inc -I$ui_src/cui/source/inc -I$ui_src/cui/source/options)
                    defs+=(-UVCL_DLLIMPLEMENTATION -DCUI_DLLIMPLEMENTATION) ;;
            esac ;;
        *) echo "Unknown UI source $1" >&2; return 1 ;;
    esac
    ui_flags=("${flags[@]}")
    if ((${#first[@]})); then ui_flags=("${first[@]}" "${ui_flags[@]}"); fi
    if ((${#defs[@]})); then ui_flags+=("${defs[@]}"); fi
}
