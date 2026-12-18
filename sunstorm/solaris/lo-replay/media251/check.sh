set -eu
here=$(pwd)
p=$here/libreoffice/program
export LD_LIBRARY_PATH=$p:$here/extra:/usr/openwin/lib:/usr/lib
uname -a
/usr/sbin/prtconf | head -4
swap -s || echo "swap returned a nonzero status"
df -k /var/tmp /export/home || echo "Review mounted filesystems"
ls -l "$p/soffice.bin"
ldd "$p/soffice.bin" >/var/tmp/lo-ldd 2>&1 || echo "Loader returned a nonzero status"
head -8 /var/tmp/lo-ldd
egrep 'not found|error|version' /var/tmp/lo-ldd | head -25
ldd -r "$p/soffice.bin" >/var/tmp/lo-reloc 2>&1 || :
egrep 'not found|error|version|fatal' /var/tmp/lo-reloc | head -30
wc -l /var/tmp/lo-reloc
"$p/soffice.bin" --version
