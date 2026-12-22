#!/bin/bash
# Build the optional registry readers against the current ordered helper link.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
out=${1:?absolute scratch directory}
helper=${2:?ordered helper directory}
[[ $out == /* && $helper == /* ]]
mkdir "$out"
cd /tmp/check
source "$m/registry-link251.inc"
python3 "$m/registry-providers251.py" /src "$out"
registry_flags251
registry_readers251
registry_plugins251
registry_link251
