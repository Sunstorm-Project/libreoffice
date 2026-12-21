#!/bin/bash
set -eu
source /out/media251/ui-flags251.sh
python3 native-ui251.py /src "$w"
python3 cde-only251.py
python3 icon-index251.py /tmp/check/instdir/share/config/images_colibre.zip
python3 indexed-icons251.py
source png-demand251.sh /src
cc=sparc-sun-solaris2.7-g++
for name in ImplImageTree menu menubarwindow brdwin status scrbar toolbarlayoutmanager menubarmanager closedispatcher Theme settings themecolors colorcfg appearance; do
  defs=(-I/src/vcl/source/image -I/src/framework/source/dispatch -I/src/framework/source/uielement -I/src/vcl/source/control -I/src/vcl/source/window -I/src/framework/inc -I/src/framework/source/layoutmanager -I/src/framework/source/inc -I/src/vcl/source/inc)
  if [[ "$name" = toolbarlayoutmanager || "$name" = menubarmanager || "$name" = closedispatcher ]]; then defs+=(-UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION); fi
  if test "$name" = Theme; then defs+=(-UVCL_DLLIMPLEMENTATION -DSFX2_DLLIMPLEMENTATION -I/src/sfx2/inc); fi
  if test "$name" = colorcfg; then defs+=(-UVCL_DLLIMPLEMENTATION -DSVT_DLLIMPLEMENTATION -I/src/svtools/inc -I/src/svtools/source/config); fi
  if test "$name" = settings; then defs+=(-I/src/vcl/source/app); fi
  first=()
  if test "$name" = appearance; then
    first=(-I/src/cui/inc -I/src/cui/source/inc -I/src/cui/source/options)
    defs+=(-UVCL_DLLIMPLEMENTATION -DCUI_DLLIMPLEMENTATION)
  fi
   if [[ "$name" = toolbarlayoutmanager || "$name" = menubarmanager || "$name" = closedispatcher ]]; then first=(-I/src/framework/inc); fi
  "$cc" "${first[@]}" "${flags[@]}" "${defs[@]}" -c "${name}251.cxx" -o "${name}251.o"
done
python3 cde-link251.py
