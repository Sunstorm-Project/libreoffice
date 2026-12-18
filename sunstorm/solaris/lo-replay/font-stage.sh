#!/bin/bash
set -eu
dest=$1/share/fonts/truetype
file=/out/downloads/liberation-fonts-ttf-2.1.5.tar.gz
echo "7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0  $file" | sha256sum -c -
tar xzf "$file" --strip-components=1 -C "$dest" --wildcards '*/Liberation*.ttf'
tar xOf "$file" liberation-fonts-ttf-2.1.5/LICENSE >"$dest/LICENSE-Liberation"
test "$(find "$dest" -name 'Liberation*.ttf'|wc -l)" = 12
sed -i '1a export FONTCONFIG_FILE=${FONTCONFIG_FILE:-/opt/sst/etc/fonts/fonts.conf} FONTCONFIG_PATH=${FONTCONFIG_PATH:-/opt/sst/etc/fonts}' "$1/program/soffice"
# Solaris 7 /bin/sh cannot parse $(...) or export VAR=value.
for name in soffice swriter scalc sdraw simpress smath sbase; do
  sed -i '1s@^#!/bin/sh$@#!/bin/ksh@' "$1/program/$name"
  grep -q '^#!/bin/ksh$' "$1/program/$name"
done
sed -i 's@| grep -q "cc"@| /usr/xpg4/bin/grep -q "cc"@; /^case "$(uname -s)" in$/a SunOS)\n    export LD_LIBRARY_PATH="$sd_prog:/opt/sst/lib:/usr/openwin/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\n    ;;
' "$1/program/soffice"
grep -q '^SunOS)' "$1/program/soffice"
