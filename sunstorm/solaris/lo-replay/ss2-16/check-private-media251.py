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
        result=subprocess.run(['/bin/sh',runner,*command.split()[2:]],cwd=root)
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
    writer=runpy.run_path(str(here/'exercise-large-writer251.py'))['LargeWriter']
    desk=object.__new__(writer)
    desk.app='writer'
    desk.vm=root
    launch=desk.fixture_command(large=True)
    first=launch('saved',initial=True)
    assert len(first)<80 and first.split()[2]=='large'
    assert invoke(first.replace(' odt ',' ods '),2)==[]
    assert invoke(first.replace(' saved ',' returned '),2)==[]
    (root/'tdf120731.odt').write_text('large fixture\n')
    assert invoke(first)==['saved','large fixture','']
    file=root/('ss'+first.split()[3])/'sample.odt'
    file.write_text('edited\n')
    assert invoke(launch('returned'))==['returned','edited','']
    file.write_bytes(b'')
    assert invoke(launch('returned'),1)==['document-failed 1']
    file.unlink()
    file.symlink_to(root/'tdf120731.odt')
    assert invoke(launch('returned'),1)==['document-failed 1']
    assert (root/'tdf120731.odt').read_text()=='large fixture\n'
    # Trace only the fresh launcher with this PID. The regular file
    # stands in for a serial device, so the last redirect owns the bytes.
    heads=runpy.run_path(str(here/'exercise-headings251.py'))['Headings']
    probe=runpy.run_path(str(here/'menu-observations251.py'))
    (root/'office-run.sh').write_text(
        'test "$1" = reopen || exit 8\n'
        'if test "$SST251_CONTROL_TRACE" = 1; then\n'
        'mkdir "$PWD/lo251.$$" || exit 9\n'
        'echo "unrelated diagnostic" >"$PWD/lo251.$$/log"\n'
        'if test "$TRACE" = full; then\n'
        'echo "control251 menu 1 1 0 1" >>"$PWD/lo251.$$/log"\n'
        'echo "control251 row 1 0 1 2 1 0 12345678" >>"$PWD/lo251.$$/log"\n'
        'echo "control251 end 1" >>"$PWD/lo251.$$/log"\n'
        'fi\nfi\nexit "$FAIL"\n'.replace('$PWD/',folder+'/'))
    for app in ('writer','calc','draw'):
        desk=object.__new__(heads)
        desk.app=app
        desk.vm=root
        os.environ.update(TRACE='full',FAIL='0')
        launch=desk.fixture_command()
        first=launch('saved',initial=True)
        assert len(first)<80 and first.split()[2]=='catalog'
        result=invoke(first)
        assert result[-2:]==['saved','fixture'] and len(result)==7,result
        assert not any('unrelated' in line for line in result)
        trace=probe['trace_block']('\r\n'.join(result).encode(),desk.nonce)
        assert len(trace.splitlines())==3
        assert invoke(launch('returned'))==['returned','fixture']
        os.environ['TRACE']='missing'
        assert invoke(desk.fixture_command()('saved',True),1)==['document-failed 1']
        os.environ.update(TRACE='full',FAIL='7')
        assert invoke(desk.fixture_command()('saved',True),7)==['document-failed 7']
    # The private clip build traces only the initial blank Writer launches.
    # Rows 0 and 1 visible versus all 17 rows, with no text transferred.
    doc=runpy.run_path(str(here/'exercise-documents251.py'))
    history=runpy.run_path(str(here/'exercise-history251.py'))
    (root/'office-run.sh').write_text(
        'test "$1" = reopen || exit 8\n'
        'if test "$SST251_CLIP_TRACE" = 1; then\n'
        'mkdir "$PWD/lo251.$$" || exit 9\n'
        'echo "unrelated diagnostic" >"$PWD/lo251.$$/log"\n'
        'echo "clip251 1 252 213 2 17 1142 870 2 1 00000003 0001ffff 00000000 00000000" >>"$PWD/lo251.$$/log"\n'
        'echo "clip251 2 290 213 1 17 1142 870 1 3 0001ffff 00000000 00000000 00000000" >>"$PWD/lo251.$$/log"\n'
        'if test "$SST251_CLIP_LIVE" = 1; then grep "^clip251 " "$PWD/lo251.$$/log" >&4; fi\n'
        'fi\nexit "$FAIL"\n'.replace('$PWD/',folder+'/'))
    os.environ.update(FAIL='0',SST251_HISTORY_PROBE='1')
    clipboard=runpy.run_path(str(here/'exercise-clipboard251.py'))['Clipboard']
    for cls in (doc['Documents'],history['History'],clipboard):
        desk=object.__new__(cls)
        desk.vm=root
        desk.app='writer'
        desk.enable_clip_trace()
        launch=desk.fixture_command()
        first=launch('saved',True)
        assert len(first)<80 and first.split()[2]==('cliplive' if cls is clipboard else 'clip')
        assert invoke(first.replace(' odt ',' ods '),2)==[]
        assert invoke(first.replace(' saved ',' returned '),2)==[]
        result=invoke(first)
        assert result[-2:]==['saved','fixture'] and len(result)==6,result
        data='\r\n'.join(result).encode()
        records=doc['clip_records'](data,desk.clip_nonce)
        assert [r['first_column_mask'] for r in records]==[3,131071]
        assert [r['column_masks'] for r in records]==[[3,131071],[131071]]
        if cls is clipboard:
            desk.folder=root
            desk.offset=0
            (root/'serial.log').write_bytes(data.split(b'clip-end-')[0])
            def fail_edit():
                raise ValueError('failed selection')
            desk.clipboard_edit=fail_edit
            try:
                desk.edit()
            except ValueError as error:
                assert str(error)=='failed selection'
            else:
                raise AssertionError('clipboard failure lost')
            import json
            assert json.loads((root/'caret-partial.json').read_text())==records
        for bad in (data+ b'\n'+data,data.replace(b'clip-end-',b'wrong-'),
                    data.replace(b'870 1 3',b'870 1 1'),
                    data.replace(b'00000000',b'00000001'),
                    data.replace(b'clip251 2',b'clip251 1'),data.replace(b'0001ffff',b'0003ffff'),
                    data.replace(b'clip251 1',b'other 1'),data.replace(b'00000003',b'0000oops')):
            try:
                doc['clip_records'](bad,desk.clip_nonce)
            except ValueError:
                pass
            else:
                raise AssertionError('accepted malformed caret data')
        assert invoke(launch('returned'))==['returned','fixture']
        desk.app='calc'
        desk.enable_clip_trace()
        assert desk.fixture_command()('saved',True).split()[2]=='new'
    del os.environ['SST251_HISTORY_PROBE']
    # A chooser trial launches only a blank editor. Model user acceptance,
    # cancellation, I/O error and an already occupied destination.
    launch=runpy.run_path(str(here/'exercise-file-io251.py'))['launch']
    (root/'office-run.sh').write_text(
        'test "$#" = 1 && test "$1" = "$APP" || exit 8\n'
        'if test "$WRITE" = yes; then echo document >"$FILE"; fi\nexit "$FAIL"\n')
    for app,ext in [('writer','odt'),('calc','ods'),('draw','odg')]:
        token=os.urandom(4).hex()
        file=root/('ss'+token)/('sample.'+ext)
        os.environ.update(APP=app,FILE=str(file),WRITE='yes',FAIL='0')
        save=launch(app,token,'saved')
        load=launch(app,token,'returned')
        assert invoke(load,1)==['document-failed 1']
        assert invoke(save)==['saved','document']
        assert invoke(save,1)==['document-failed 1']
        os.environ['WRITE']='no'
        assert invoke(load)==['returned','document']
        os.environ['FAIL']='7'
        assert invoke(load,7)==['document-failed 7']
        os.environ['FAIL']='0'
        file.unlink()
        file.symlink_to(root/('blank.'+ext))
        assert invoke(load,1)==['document-failed 1']
        assert invoke(launch(app,os.urandom(4).hex(),'saved'),1)==['document-failed 1']
        assert invoke(load.replace('returned','prepared'),2)==['document-failed 2']
        assert invoke(load.replace(token,'../bogus'),2)==[]
print('Private setup, launch, chooser I/O, no overwrite, error propagation and path guards verified')
