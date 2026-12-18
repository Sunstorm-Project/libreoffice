#!/bin/bash
set -euo pipefail
cd /out/media251
export SST251_ADVICE=1 SST251_LOCAL_CALLS=1 STRICT=1
python3 desktop251.py soffice.bin
executable=/tmp/desktop251-local/advice/soffice.bin
sparc-sun-solaris2.7-strip --strip-unneeded -o dep-advice251.bin "$executable"
needed() { readelf -d "$1" | grep NEEDED | cut -d'[' -f2; }
diff -u <(needed advice251.bin) <(needed dep-advice251.bin)
ls -l advice251.bin dep-advice251.bin
