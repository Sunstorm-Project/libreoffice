from pathlib import Path
import sys,subprocess,os
mode,name=sys.argv[1:]
p=Path(name)
if mode=='index':
 s=p.read_text()
 a='        0, 0, 2, 0,'
 assert s.count(a)==1 and 'OpenOffice_dat' in s
 p.write_text(s.replace(a,'        1, 0, 2, 0,'))
elif mode=='rule':
 i=Path('/tmp/check/workdir_for_build/UnpackedTarball/icu/source')
 out=p.with_suffix('.big.brk')
 subprocess.run([i/'bin/icupkg','-tb',p,out],env=dict(os.environ,LD_LIBRARY_PATH=str(i/'lib')),check=True)
 assert out.read_bytes()[:16]==bytes.fromhex('0020da27001400000100020042726b20')
 out.replace(p)
else:raise SystemExit(mode)
