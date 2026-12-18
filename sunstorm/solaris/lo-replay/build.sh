#!/bin/bash
set -eo pipefail
cd /tmp/check
bash /out/make.sh WITH_GSSAPI= -k build 2>&1 | sed -u '/^S=\/src &&/d' 
