#!/bin/bash
set -eu
cd /tmp/check
export PATH=/opt/cross/bin:$PATH
BUILDDIR=$PWD make -f /src/Makefile.gbuild -j${SST_JOBS:-3} nodep=1 "$@"
