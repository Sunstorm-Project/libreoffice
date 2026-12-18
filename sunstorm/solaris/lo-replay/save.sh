set -x
umask 077
ulimit -c 0
export HOME=$PWD TMPDIR=$PWD PATH=/usr/bin:/usr/sbin:/opt/sst/bin:/usr/openwin/bin
export LC_ALL=C
unset DISPLAY LD_LIBRARY_PATH FONTCONFIG_FILE FONTCONFIG_PATH
set -e
p=$PWD/libreoffice/program
mkdir saved
for pair in odt:writer8 ods:calc8 odg:draw8; do
 ext=${pair%:*}
 "$p/soffice" "-env:UserInstallation=file://$PWD/profile" --headless --norestore --convert-to "$pair" --outdir "$PWD/saved" "$PWD/sun.$ext"
 test -s "saved/sun.$ext"
done
