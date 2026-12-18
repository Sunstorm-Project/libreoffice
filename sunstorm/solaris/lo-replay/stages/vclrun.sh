umask 077
ulimit -c 0
export HOME=$PWD TMPDIR=$PWD
export PATH=/usr/bin:/usr/sbin:/opt/sst/bin:/usr/openwin/bin
export LD_LIBRARY_PATH=$PWD/libreoffice/program:/opt/sst/lib:/usr/openwin/lib
export LC_ALL=C
unset DISPLAY
export FONTCONFIG_FILE=/opt/sst/etc/fonts/fonts.conf FONTCONFIG_PATH=/opt/sst/etc/fonts SAL_LOG=+WARN
p=$PWD/libreoffice/program
export DISPLAY=:$1 XAUTHORITY=$PWD/auth$1 OPENWINHOME=/usr/openwin
export SAL_USE_VCLPLUGIN=gen
out=stage$1
if who | grep console || ps -eo comm | /usr/bin/egrep 'Xsun|Xorg|dtlogin|dtwm|olwm' || ls -d /tmp/.X11-unix/X$1 >/dev/null 2>&1; then echo display_busy; exit 77; fi
LD_LIBRARY_PATH=/opt/sst/lib:/usr/openwin/lib ./Xsun "$DISPLAY" -auth "$XAUTHORITY" -dev /dev/fb >"$out/xs.log" 2>&1 &
xs=$!
cleanup() {
 for child in "$app" "$xs"; do
  if [ -n "$child" ]; then
    if kill -0 "$child" 2>/dev/null; then kill "$child"; fi
    wait "$child"; echo child=$child status=$?
  fi
 done
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
sleep 7
kill -0 "$xs" || { head -10 "$out/xs.log"; exit 1; }
gzip -dc "$out/trace.gz" > "$out/libuno_cppuhelpergcc3.so.3" || exit 8
echo "a936ba1a533a38007064840a196cc2de4e3c7600f520481803f9b3c418155e75  $out/libuno_cppuhelpergcc3.so.3" | sha256sum -c - || exit 8
sed "s@\$[{]ORIGIN[}]@file://$p@g" "$p/unorc" >"$out/unorc" || exit 9
gzip -dc "$out/canonical-tag.gz" >"$out/libi18nlangtag.so" || exit 8
echo "9af71e9da333375f296a6735ccbec1d8f8ed05394db5333c12a41147c52c32d9  $out/libi18nlangtag.so" | sha256sum -c - || exit 8
gzip -dc "$out/stream.gz" > "$out/libcomphelper.so" || exit 8
echo "81a0ff27bcf6325170d0031ecb47603a16d7d848a8d141662686eb042a0c29a8  $out/libcomphelper.so" | sha256sum -c - || exit 8
gzip -dc "$out/vcl8.gz" > "$out/libvcllo.so" || exit 8
echo "76af34f368b37388e12af6b3f75b2c987721509ac611e71efb52589ba600bf6a  $out/libvcllo.so" | sha256sum -c - || exit 8
export LD_LIBRARY_PATH=$PWD/$out:$LD_LIBRARY_PATH
ldd "$p/soffice.bin" | grep "$out/libi18nlangtag.so" || exit 8
ldd "$p/soffice.bin" |/usr/bin/egrep 'libuno_cppuhelper|libi18nlangtag'
ldd "$p/live$1" | grep "$out/libcomphelper.so" || exit 8
ldd "$p/live$1" | grep "$out/libvcllo.so" || exit 8
mkdir -p "$out/profile/user"
cat >"$out/profile/user/registrymodifications.xcu" <<END
<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Office.Common/Save/Document"><prop oor:name="GenerateThumbnail" oor:op="fuse"><value>false</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/History"><prop oor:name="RecentDocsThumbnail" oor:op="fuse"><value>false</value></prop></item>
</oor:items>
END
cp -R "$p/../share/registry" "$out/reg" || exit 8
echo "0f7be2411e6b2767d970159b1c99aff995a8c1bbb2c92252cfff6824a2665f8d  $p/../share/registry/main.xcd" | sha256sum -c - || exit 8
gzip -dc "$out/main.xcd.gz" > "$out/reg/main.xcd" || exit 8
echo "3b6d40e2e49fe6728e309eec9839948417038b91c3f65dea215117f91c118914  $out/reg/main.xcd" | sha256sum -c - || exit 8
echo "b49213dc9f405a876b66ba38cc0d6e78e43e3e2ecbda50b2e7019455a9ba61cc  $p/../share/registry/impress.xcd" | sha256sum -c - || exit 8
gzip -dc "$out/impress.xcd.gz" > "$out/reg/impress.xcd" || exit 8
echo "988f92132e240af8f651b7403197d3901b3441b228a3fa5d769f8d8c29965879  $out/reg/impress.xcd" | sha256sum -c - || exit 8
layers=$(sed -n 's/^CONFIGURATION_LAYERS=//p' "$p/fundamentalrc" | sed "s@[$][{]BRAND_BASE_DIR[}]/share/registry@file://$PWD/$out/reg@g")
case "$layers" in xcsxcu:file://*/reg*) ;; *) exit 8 ;; esac
export SST_TRACE_DIR=$PWD/$out
"$p/live$1" "-env:CONFIGURATION_LAYERS=$layers" "-env:UserInstallation=file://$PWD/$out/profile" --norestore --nologo "$PWD/$out/blank.odt" >"$out/log" 2>&1 &
app=$!
./memsplit "$app" >"$out/timeline" 2>&1 &
monitor=$!
i=0
until "$out/keys" ready; do
 kill -0 "$app" || { tail "$out/log";exit 2; }
 i=$((i+1)); [ "$i" -lt 80 ] || exit 3
 sleep 5
done
j=0
for phase in blank type scroll save again third;do
 j=$((j+1))
 echo "BEGIN $phase"
 date -u
 case "$phase" in
  blank) ;;
  again|third) "$out/keys" edit || exit 4; sleep 12; "$out/keys" save || exit 4 ;;
  *) "$out/keys" "$phase" || exit 4 ;;
 esac
 sleep 12
 last=none
 stable=0
 i=0
 while [ "$stable" -lt 3 ];do
  sleep 5
  kill -0 "$app" || { tail "$out/log";exit 5; }
  cpu=$(ps -p "$app" -o time |tail -1)
  if [ "$cpu" = "$last" ];then stable=$((stable+1));else stable=0;fi
  last=$cpu
  i=$((i+1)); [ "$i" -lt 100 ] || break
 done
 touch "$out/ask$j"
 k=0
 until [ -f "$out/done$j" ]; do
  sleep 2
  k=$((k+1))
  [ "$k" -lt 40 ] || { tail "$out/log";exit 10; }
 done
 head -1 "$out/result$j"
 case "$phase" in save|again|third) cp "$out/blank.odt" "$out/$phase.odt" ;; esac
 "$out/map" "$app" >"$out/$phase.map" || exit 6
 head -1 "$out/$phase.map"
 ps -p "$app,$xs" -o pid,rss,vsz,time,comm
 grep '^sample' "$out/timeline"|tail -1
 grep -c '^CREATE ' "$out/log" >"$out/$phase.count"
echo "SHOT_$phase."
 sleep 12
done
ls -l "$out/blank.odt"
tail -4 "$out/log"
