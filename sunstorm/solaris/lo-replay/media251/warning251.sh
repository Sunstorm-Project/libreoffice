#!/bin/bash
set -eu
cd /out/media251
save=$(mktemp -d)
cp native-gen.so native-gen.list native-widget.o native-panel.o "$save/"
trap 'cp "$save"/* ./' EXIT
export NATIVE_WARNING251=1
bash native-gen251.sh
stem=warning-gen
if [[ ${INFO_PLUGIN251:-0} == 1 ]]; then stem=info-plugin; fi
if [[ ${DIALOG_PLUGIN251:-0} == 1 ]]; then stem=dialog-plugin; fi
if [[ ${WARNING_PROBE251:-0} == 1 ]]; then stem=warning-test; fi
python3 - "$stem" <<'END'
from pathlib import Path
import sys
s=Path("native-gen.list").read_text()
obj="/tmp/check/workdir/CxxObject/vcl/unx/generic/gdi/X11CairoSalGraphicsImpl.o"
assert s.count(obj)==1
assert b"SST251_XSCROLL" in Path("copy8-251.o").read_bytes()
assert "copyIndexed251" in Path("copy8-251.cxx").read_text()
assert s.count("/out/media251/native-x11sys.o")==1
# Older copy8 inventories were generated before the mandatory Motif warning overlay.
base=Path("copy8-251.list").read_text().replace("/tmp/check/workdir/CxxObject/vcl/unx/x11/x11sys.o","/out/media251/native-x11sys.o")
assert s.replace(obj,"/out/media251/copy8-251.o")==base
Path(sys.argv[1]+"251.list").write_text(s.replace(obj,"/out/media251/copy8-251.o"))
END
if [[ ${SELECTION_STOP251:-0} == 1 ]]; then
    [[ "$stem" == dialog-plugin ]]
    python3 selection-stop251.py
    source <(head -8 native-gen251.sh)
    sparc-sun-solaris2.7-g++ "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c selection-stop251.cxx -o selection-stop251.o
    stem=selection-stop
fi
COPY8251=1 SERVICE_ADVICE251=1 python3 module-advice251.py
tar -xOf "${stem}251.tar" libvclplug_genlo.so > "${stem}251.so"
for sym in SST251_XSCROLL XmMessageBoxGetChild; do
    grep -aq "$sym" "${stem}251.so"
done
