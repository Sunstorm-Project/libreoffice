#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Rebuild the three private links and keep the generated locale object lists
# alive for the document batch. All scratch paths belong to this build.
set -euo pipefail
media=$(cd "$(dirname "$0")" && pwd)
work=${1:?fresh scratch directory}
export SST251_PRIVATE_OUTPUT=${2:?fresh runtime/private}
export SST251_PRIVATE_RUNTIME=${3:?shared C++ runtime}
export SST251_CONTROL=${4:?original unstripped pipewake control}
core=${5:?interaction link core}
for file in "$SST251_PRIVATE_RUNTIME" "$SST251_CONTROL" "$core"; do
    [[ $file == /* && -s $file ]]
done
[[ $work == /* && $SST251_PRIVATE_OUTPUT == /* ]]
mkdir "$work" "$SST251_PRIVATE_OUTPUT"
mkdir "$work/tables" "$work/services"
unset SST251_SHARED_UNWIND SST251_STRING_TRACE_HELPER SST251_STRING_STATS \
    SST251_MEDIA SST251_LIBS SST251_STRING_COMMANDS
export SST251_COMPACT_STRINGS=1 SST251_STRING_BANDS=1 SST251_SIZED_BUFFERS=1 SST251_READONLY_FRAMES=1
export SST251_STRING_WORK="$work/strings"
bash "$media/string-pages251.sh" >"$work/strings.log" 2>&1
bash "$media/interaction-demand251.sh" "$work/interaction" "$core" >"$work/interaction.log" 2>&1
cp "$media"/{desktop251.py,locale-tables251.py} "$work/tables/"
cp "$media"/{desktop251.py,locale-services251.py,private-unwind251.py,readonly-frames251.ld} "$work/services/"
(cd "$work/tables" && bash "$media/locale-tables251.sh") >"$work/tables.log" 2>&1
(cd "$work/services" && bash "$media/locale-services251.sh" "$work/tables") >"$work/services.log" 2>&1
cmp "$work/strings/candidate.so" "$SST251_PRIVATE_OUTPUT/control/libuno_sal.so.3"
cmp "$work/interaction/libsstinteraction.so" "$SST251_PRIVATE_OUTPUT/control/libsstinteraction.so"
cmp "$work/services/linked/libsstcalendar.so" "$SST251_PRIVATE_OUTPUT/control/libsstcalendar.so"
