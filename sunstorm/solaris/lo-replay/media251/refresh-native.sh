#!/bin/bash
# Refresh just the plugin on an independent copy of the last staged image.
set -eu
source_dir=$1
test -f "$source_dir/libreoffice/program/libvclplug_genlo.so"
d=$(mktemp -d /private/tmp/lo-office251.XXXXXX)
echo "$d"
cp -cR "$source_dir/." "$d/"
cp native-gen.so "$d/libreoffice/program/libvclplug_genlo.so"
cmp native-gen.so "$d/libreoffice/program/libvclplug_genlo.so"
cd "$d"
COPYFILE_DISABLE=1 tar -cf "$d.iso" --format iso9660 libreoffice office-run.sh watch251 fonts.conf lean-profile.xcu blank.odt blank.ods blank.odg pipewake pipecheck checkpipe.sh
ls -lh "$d.iso"
