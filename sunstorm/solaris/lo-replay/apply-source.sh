#!/bin/bash
# Apply only to an extracted LibreOffice source tree. No SDK is required.
set -euo pipefail
if test "$#" -ne 1 || ! test -f "$1/Repository.mk" || test -e "$1/.git"; then
    echo "Usage: $0 DISPOSABLE_SOURCE_TREE" >&2
    exit 2
fi
src=$(cd "$1" && pwd)
cd "$(dirname "$0")"

# A failed edit must stop this build. Always enable Python's anchor checks.
apply() {
    python3 -E "$1.py" "$src"
}

# Solaris desktop and local service policy
apply local-only
apply desktop-port
apply source-messages
apply startup-tables
apply media251/xml-storage-demand251
apply model-arguments
apply media-arguments
python3 -E extension-policy.py listeners "$src/linguistic/source/lngsvcmgr.cxx" \
    "$src/svx/source/smarttags/SmartTagMgr.cxx"

# Shared service and configuration storage. Keep each series in order.
apply service-storage
apply service-names
apply service-catalog
apply query-bases
apply config-names
apply config-storage
apply filter-storage

# Document data and streaming
apply package-demand
apply save-memory
apply package-buffers
apply xml-stream
apply xml-output
apply odf-services
apply media251/calc-streams251
apply media251/draw-streams251
apply media251/writer-streams251
apply payload-storage

# Writer, Calc and Draw data
apply csv-demand
apply calc-styles
apply calc-defaults
apply draw-layout
apply draw-scanner
apply draw-geometry
apply drawing-defaults
apply alpha-rows
apply shape-hyphenation
apply sorter-prefs
apply writer-web
apply writer-table-demand
python3 -E media251/calc-breaks251.py --apply "$src/sc"

# Memory limits and display resource lifetimes
apply media251/view-cache251
apply cache-budget
apply font-demand
apply document-release
apply graphics-storage
apply graphic-pressure
apply drawing-buffers
apply embedded-cache
apply calc-paint

# Load optional providers after applying the module and library edits.
apply document-demand
apply operation-providers

# X11 backend, eight-bit surfaces and SPARC V7 alignment
apply x11-only
apply depth8
apply draw-align
