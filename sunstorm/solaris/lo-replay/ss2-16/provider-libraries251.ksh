set -eu
sleep 18
ps -e | grep soffice | read id rest
ls -td /var/tmp/lo251.* | head -1 | read dir
test -s $dir/process.log
while kill -0 $id 2>/dev/null
do
wc -l $dir/process.log | read start rest
/usr/proc/bin/pldd $id >$dir/maps251
wc -l $dir/process.log | read stop rest
echo snapshot251 $id $start $stop $dir
grep libsofficeapp.so $dir/maps251
grep libsst $dir/maps251 || true
grep libswlo $dir/maps251 || true
grep libsclo $dir/maps251 || true
grep libsdlo $dir/maps251 || true
echo end251 $id
sleep 7
done
