#!/bin/bash
# Generate the existing SS2 reports and a per-operation comparison from one run.
set -eu
context=no
if [ "${1:-}" = --host-context ]; then
    context=yes
    shift
fi
geometry=()
case ${1:-} in
    --maximized) geometry=("$1"); shift ;;
    --maximized-ui-reference) geometry=("$1" "${2:?missing maximized UI reference}"); shift 2 ;;
esac
if [ "$#" -ne 5 ]; then
    echo "usage: $0 [--host-context] [--maximized | --maximized-ui-reference UI] reference reference-map candidate candidate-map new-report-directory" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$5"
python3 "$here/phase-cost251.py" "$3" --marked >"$5/phases.log"
python3 "$here/suite-traffic251.py" "$4" "$3" --split-navigation >"$5/traffic.log"
python3 "$here/suite-files251.py" "$4" "$3" >"$5/files.tsv"
python3 "$here/check-compare-cost251.py" "$3" "$4" "$5/phases.log" "$5/files.tsv"
python3 "$here/compare-cost251.py" ${geometry[@]+"${geometry[@]}"} "$1" "$2" "$3" "$4" >"$5/comparison.log"
if [ "$context" = yes ]; then
    python3 "$here/cpu-windows251.py" "$1" --host-context "$2" >"$5/reference-launches.log"
    python3 "$here/cpu-windows251.py" "$3" --host-context "$4" >"$5/candidate-launches.log"
fi
cat "$5/comparison.log"
