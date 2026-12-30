set -eu
sleep 6
ps -e | grep soffice | read id rest
exec /mnt/page-window251 $id
