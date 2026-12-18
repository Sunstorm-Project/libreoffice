#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
export SS2_TEST_RAM=64
exec bash boot.sh
