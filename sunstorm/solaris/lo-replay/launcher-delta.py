import tarfile,hashlib,io
from pathlib import Path
def read(n):return {k:v for v,k in (s.split('  ',1) for s in Path(n).read_text().splitlines())}
a,b=map(read,['pre-launcher.manifest','manifest.sha256'])
assert a.keys()==b.keys()
changed=sorted(k for k in a if a[k]!=b[k])
print(changed)
assert changed==sorted('libreoffice/program/'+n for n in 'soffice sbase scalc sdraw simpress smath swriter'.split())
with tarfile.open('desktop.tar.gz','r|gz') as t,tarfile.open('launch.tar','w') as dst:
 for f in t:
  if f.name in changed:
   data=t.extractfile(f).read()
   assert data.startswith(b'#!/bin/ksh') and hashlib.sha256(data).hexdigest()==b[f.name]
   dst.addfile(f,io.BytesIO(data))
Path('launcher.sh').write_text('''umask 077
ulimit -c 0
export HOME=$PWD TMPDIR=$PWD PATH=/usr/bin:/usr/sbin:/opt/sst/bin:/usr/openwin/bin LC_ALL=C
unset DISPLAY LD_LIBRARY_PATH FONTCONFIG_FILE FONTCONFIG_PATH
set -e
echo "'''+hashlib.sha256(Path('launch.tar').read_bytes()).hexdigest()+'''  launch.tar" | sha256sum -c -
/opt/sst/bin/tar mxf launch.tar
sha256sum -c - <<'LIST'
'''+''.join(b[n]+'  '+n+'\n' for n in changed)+'''LIST
./libreoffice/program/soffice "-env:UserInstallation=file://$PWD/profile" --headless --version
''')
