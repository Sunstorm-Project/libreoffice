#!/bin/bash
set -euo pipefail
cd /tmp/check
stage=$(mktemp -d)/libreoffice
python3 /out/stage.py "$stage"
python3 /out/extension-policy.py backup config_host/config_extensions.h "$stage/program/sofficerc"
bash /out/font-stage.sh "$stage"
python3 /out/audit.py "$stage"
python3 /out/local-audit.py "$stage"
python3 /out/desktop-audit.py "$stage"
bash /out/verify-icu.sh "$stage"
python3 /out/verify-break.py "$stage"
bash /out/verify-runtime.sh "$stage"
cd "${stage%/*}"
chmod -R go-w libreoffice
find libreoffice -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum >manifest.sha256
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 -cf - libreoffice | gzip -n -2 >desktop.tar.gz
gzip -t desktop.tar.gz
cp desktop.tar.gz manifest.sha256 /out/
cd /out
sha256sum desktop.tar.gz >desktop.tar.gz.sha256
sha256sum -c desktop.tar.gz.sha256
