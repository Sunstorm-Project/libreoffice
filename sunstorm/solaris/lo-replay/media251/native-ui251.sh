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
  ui_flags_for "$name"
  "$cc" "${ui_flags[@]}" -c "${name}251.cxx" -o "${name}251.o"
done
python3 cde-link251.py
