#!/bin/bash
# Run inside the replay container with generated toolbar251.hxx and icons251.h.
set -eu
cd /out/media251
export SST251_NATIVE=1
bash native-ui251.sh
bash native-gen251.sh
python3 merge251.py
bash bundle-merge.sh
readelf --dyn-syms -W native-gen.so | grep 'sst251_ui_v2$'
