set -eu
sleep 18
ps -e | grep soffice | read id rest
ls -td /var/tmp/lo251.* | head -1 | read dir
test -s $dir/process.log
cd $dir
echo mounted251 $id $dir
while kill -0 $id 2>/dev/null
do
wc -l process.log | read start rest
/usr/proc/bin/pldd $id >maps251
wc -l process.log | read stop rest
sed 1d maps251 >libs251
grep /mnt/ libs251 >now251
wc -l now251 | read count rest
echo snapshot251 $id $start $stop $dir
if test -f last251 && cmp -s now251 last251
then
echo same251 $count
else
echo list251 $count
cat now251
mv now251 last251
fi
echo end251 $id
sleep 7
done
echo stopped251 $id
