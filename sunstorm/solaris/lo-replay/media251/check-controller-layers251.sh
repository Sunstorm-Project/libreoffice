#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# The ordinary resource layer must override a stored service and add
# an omitted Value without changing any sibling or the second read.
set -euo pipefail
mkdir -p controller-layer/res
cat >controller-layer/res/commands.xcd <<'XML'
<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office.UI" oor:name="Controller">
<node oor:name="Registered"><node oor:name="PopupMenu"><node oor:name="c1">
<prop oor:name="Controller"><value>com.example.LayeredController</value></prop>
<prop oor:name="Value"><value>layer-value</value></prop>
</node></node></node>
</oor:component-data></oor:data>
XML
for label in before after; do
    reg=$1
    if [[ $label == after ]]; then reg=$2; fi
    CONFIGURATION_LAYERS="xcsxcu:file://$reg res:file://$reg res:file://$PWD/controller-layer" \
        ./test-controllers >"$label.layer" 2>"$label.layer.trace"
done
cmp before.layer after.layer
awk -F '\t' 'BEGIN {OFS="\t"} $1=="PopupMenu" && $2=="c1" {
    $5="com.example.LayeredController"; $6="layer-value"; hits++
} {print} END {if(hits!=2) exit 1}' before.rows | cmp - after.layer
