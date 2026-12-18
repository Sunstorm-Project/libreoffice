#!/bin/bash
set -eu
cd /out/media251
export SST251_LOCAL_CALLS=1
env -u STRICT python3 desktop251.py
STRICT=1 python3 desktop251.py
