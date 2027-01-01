# SPDX-License-Identifier: MPL-2.0
"""Exercise private media routing and failure handling with local files."""
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

here=Path(__file__).parent
menu=runpy.run_path(str(here/'exercise-format-menu251.py'))['MenuFormatting']
with TemporaryDirectory() as folder:
    root=Path(folder)
    os.environ['SST251_PRIVATE_MEDIA']=os.environ['SST251_SESSION_INPUT']=folder
    runner=root/'session251.sh'
    serial=root/'serial'
    source=(here/'session251.sh').read_text()
    for old,new in [('/usr/sbin/mount -F lofs -o ro /export/home/lo37 /mnt','false'),
                    ('/bin/true','true'),('/usr/openwin/bin/xset m 1 1','true'),('/dev/cua/a',str(serial)),
                    ('/var/tmp/',folder+'/'),('/mnt/',folder+'/'),('/bin/ksh','/bin/sh')]:
        assert old in source
        source=source.replace(old,new)
    runner.write_text('uuencode() { echo "$2"; cat "$1"; }\n'+source)
    (root/'office-run.sh').write_text('test "$1" = reopen || exit 8\necho "$SST251_MENU_FD" >>"$2"\nexit "$FAIL"\n')
    os.environ['FAIL']='0'
    def invoke(command,rc=0):
        serial.write_text('')
        result=subprocess.run(['/bin/sh',runner,*command.split()[2:]])
        assert result.returncode==rc,(command,result.returncode)
        return serial.read_text().splitlines()
    assert invoke('sh session mount lo123456782',1)==['lo123456782err']
    assert invoke('sh session terminal lo123456780')==['lo123456780ok']
    for app,ext in [('writer','odt'),('calc','ods'),('draw','odg')]:
        desk=object.__new__(menu)
        desk.app=app
        desk.vm=root
        desk.gesture='mnemonic' if app!='draw' else 'pointer'
        (root/('blank.'+ext)).write_text('fixture\n')
        launch=desk.fixture_command()
        first=launch('saved',initial=True)
        assert len(first)<80 and first.startswith('/bin/ksh /mnt/session251.sh ')
        assert invoke(first)==['saved','fixture','4' if app!='draw' else '']
        assert invoke(first,1)==['document-failed 1']
        again=launch('returned')
        assert again.split()[3]==first.split()[3] and again.split()[-1]!=first.split()[-1]
        assert invoke(again)[0]=='returned'
        os.environ['FAIL']='7'
        assert invoke(again,7)==['document-failed 7']
        os.environ['FAIL']='0'
        assert invoke(again.replace(again.split()[3],'../bogus'),2)==[]
print('Private setup and editor routing, no overwrite, error propagation and path guards verified')
