#!/bin/bash
# Build a complete additional object list against the prior matched core.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
reference=${SST251_REFERENCE_ELF:?}
current=${SST251_CURRENT_BUILD:?}
if [[ ${1:-} == --link ]]; then
    trial=${2:?missing coverage build}
    test -s "$trial/changes.tsv"
    test -n "${SST251_HB:?}" && test -n "${SST251_HB_SUBSET:?}"
    export trial
    cd "$trial"
    if [[ -n ${SST251_PROFILE_LINK:-} ]]; then
        # This mode replays the exact object list mapped by the traced link.
        test "${SST251_DATA_ORDER:-0}" = 0
        cmp "$SST251_PROFILE_LINK/changes.tsv" changes.tsv
        python3 "$recipes/mapped-order251.py" "$SST251_PROFILE_LINK/limited/libsofficeapp.so" \
            "${SST251_MATCHED_BLOCKS:?}" "$SST251_PROFILE_LINK/limited/layout.map" \
            "${SST251_PROFILE_TAGS:?}" >executed.ld
    else
        python3 "$recipes/block-order251.py" "$reference" "${SST251_MATCHED_BLOCKS:?}" \
            changes.tsv --archive "$SST251_HB" --archive "$SST251_HB_SUBSET" >executed.ld
        if [[ ${SST251_DATA_ORDER:-0} == 1 ]]; then
            python3 "$recipes/data-order251.py" "$reference" "$SST251_MATCHED_BLOCKS" \
                changes.tsv --archive "$SST251_HB" --archive "$SST251_HB_SUBSET" >immutable.ld
        fi
    fi
    source "$recipes/shared-link251.inc"
    exit 0
fi
test "$#" = 0
out=$(mktemp -d /tmp/coverage251.XXXXXXXX)
echo "$out"
cd "$out"
test "$reference" = "$(dirname "$reference")/libsofficeapp.so"
python3 "$recipes/suite-coverage251.py" "$(dirname "$reference")" "${SST251_MATCHED_BLOCKS:?}" "$current/limited" >scores
cut -d' ' -f1 scores >units
SST251_COVERAGE_LIST="$out/units" SST251_SUITE_SIZE=1 SST251_EXTENSION_ONLY=1 \
 SST251_FUNCTION_SECTIONS=1 SST251_OBJECTS_ONLY=1 bash "$recipes/shared-size251.sh" >build.log
build=$(head -1 build.log)
python3 "$recipes/suite-objects251.py" "$reference" "$build" --coverage-list "$out/units"
cat "$current/changes.tsv" "$build/selected.tsv" >changes.tsv
awk 'NF!=2 || seen[$1]++ {exit 1}' changes.tsv
