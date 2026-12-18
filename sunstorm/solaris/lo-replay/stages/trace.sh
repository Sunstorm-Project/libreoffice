set -eu
cd /tmp/check
s=/src/cppuhelper/source/servicemanager.cxx
l=instdir/program/libuno_cppuhelpergcc3.so.3
d=$(mktemp -d)
echo "$d"
cp -p "$s" "$d/source"
cp "$l" "$d/orig"
trap 'cp "$d/source" "$s"; bash /out/make.sh WITH_GSSAPI= Library_cppuhelper >"$d/restore.log" 2>&1 && cmp "$d/orig" "$l" && echo restored' EXIT
python3 - <<'PY'
from pathlib import Path
p=Path('/src/cppuhelper/source/servicemanager.cxx')
s=p.read_text()
for name in ('doCreateInstance','doCreateInstanceWithArguments'):
 i=s.index('{',s.index('cppuhelper::ServiceManager::Data::Implementation::'+name+'('))+1
 s=s[:i]+r'''
    if (name.getLength() < 240) {
        char line[256] = "CREATE ";
        for (sal_Int32 i=0; i<name.getLength(); ++i) line[7+i] = static_cast<char>(name[i]);
        line[7+name.getLength()] = '\n';
        (void)write(2,line,8+name.getLength());
    }
''' +s[i:]
p.write_text('#include <unistd.h>\n'+s)
PY
bash /out/make.sh WITH_GSSAPI= Library_cppuhelper >"$d/build.log" 2>&1 || { tail -10 "$d/build.log"|cut -c1-155;exit 1; }
! cmp -s "$d/orig" "$l"
sha256sum "$l" "$d/orig"
gzip -nc "$l" >/out/stages/trace.gz
