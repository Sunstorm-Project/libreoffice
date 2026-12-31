"""Host shell integration with deterministic stand-ins for guest programs."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

recipes = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent


def script(path, text):
    path.write_text('#!/bin/bash\n'+text+'\n')
    path.chmod(0o700)


with TemporaryDirectory() as folder:
    root = Path(folder)
    tmp = root/'tmp'
    media = root/'media'
    base = media/'libreoffice/program'
    base.mkdir(parents=True)
    tmp.mkdir()
    (media/'pipewake').mkdir()
    (media/'pipewake/libuno_sal.so.3').touch()
    for name in ('blank.odt','blank.ods','blank.odg','lean-profile.xcu'):
        (media/name).write_text(name)
    # Redirect the isolated fixture only. No guest mount or serial device.
    for name in ('exercise251.sh','office-run.sh'):
        text = (recipes/name).read_text().replace('/var/tmp',str(tmp)).replace('/mnt/',str(media)+'/')
        text = text.replace('/dev/cua/a',str(root/'serial')).replace('/bin/ksh','/bin/bash')
        # Keep the trace stream separate from the regular file that
        # stands in for the serial device. Other writes truncate that file.
        if name=='exercise251.sh':
            marked = 'export SST251_UI_TRACE=1' in text
            config = recipes/'libreoffice/program/libconfigmgrlo.so'
            capture_types = config.is_file() and b'typeRead251 ' in config.read_bytes()
            text = ''.join(line.replace('>'+str(root/'serial'), '>>'+str(root/'trace'))
                           if line.lstrip().startswith("egrep '^(pending251|") else line
                           for line in text.splitlines(keepends=True))
        else:
            selectable = 'SST251_RECOVERY_MODE' in text
            text = ''.join(line.replace('>'+str(root/'serial'), '>>'+str(root/'policy'))
                           if line.lstrip().startswith('echo "launch251 ') else line
                           for line in text.splitlines(keepends=True))
        script(media/name,text)
    script(root/'swap','echo swap')
    script(root/'uuencode','test -s "$1" || exit 8; case "$2" in *.failed.log) cp "$1" "$ROOT/$2";; esac; echo "$2" >> "$ROOT/reports"')
    script(root/'vmstat','''echo "$*" >> "$ROOT/samples"
if test "$FAIL" = vmstat; then exit 1; fi
echo sample
if test "$#" = 1; then exec /bin/sleep 20; fi''')
    script(root/'sleep','exit 0')
    (base/'start-prng.sh').write_text('prng_pid=4567; echo ready >> "$ROOT/events"\n')
    script(base/'prngcheck','''test "$#" = 1 && test "$1" = /var/run/egd-pool || exit 8
test -z "${LD_LIBRARY_PATH+x}" || exit 9
echo checked >> "$ROOT/events"
test "$FAIL" != service''')
    script(media/'watch251','''if test "$1" = --available; then
    test "$FAIL" != available || exit 7
    echo available >> "$ROOT/events"
    echo available251 4096 4096 1024
    exit 0
fi
if test "${SST251_PROCESS_DETAIL-0}" = 1 && test "${SST251_EGD_MODE-private}" = private; then
    test "$#" = 2 && test "$2" = 4567 || exit 16
else
    test "$#" = 1 || exit 17
fi
if test "${SST251_UNO:-0}" = 1; then
    test -f activity251 || exit 18
    echo 'uno251 tick 1' >>activity251
fi
echo row
echo "$$ 0" >watch.done''')
    script(base/'soffice.bin','''target="${!#}"
case "$target" in
    private:factory/swriter|private:factory/scalc|private:factory/sdraw)
        test ! -e blank.odt && test ! -e blank.ods && test ! -e blank.odg || exit 7 ;;
    --version) test "$#" = 2 || exit 7; echo version >> "$ROOT/events"; exit 0 ;;
    *) test -s "$target" || exit 7 ;;
esac
case "$1" in -env:UserInstallation=file://"$HOME/profile") ;; *) exit 8;; esac
case "${SST251_RECOVERY_MODE-norestore}" in
    norestore) test "$#" = 4 && test "$2" = --norestore && test "$3" = --nologo || exit 9 ;;
    normal) test "$#" = 3 && test "$2" = --nologo || exit 10 ;;
    *) exit 11 ;;
esac
if test "${SST251_EGD_MODE-private}" = system; then
    test "$SOLCOMPAT_EGD_SOCKET" = /var/run/egd-pool || exit 12
fi
if test "${SST251_UNO:-0}" = 1; then
    printf 'tree251 key /org.openoffice.Office.Writer/Cursor' >&2
    echo 'uno251 1 plain test.Service' >&3
    echo 'uno251 end 1' >&3
    echo >&2
fi
echo run >> "$ROOT/events"
echo "drawing251 created=88 possible=249"
case "$target" in
    *.odt) echo "editdefaults251 unregistered possible=60" ;;
    *.ods) echo "editdefaults251 created=0 possible=60" ;;
    *.odg) echo "editdefaults251 created=60 possible=60" ;;
esac
echo "editdefaults251other ignored"
echo "discovery251 indexed=185"
echo "typeRead251 standard 2 4175"
echo "urlFields251 185"
echo "mediaField251 185"
echo "predicateFields251 185"
echo "typeRead251extra ignored"
echo "components251 dispose 131 1048"
echo "links251 dispose 1963 1963 0 13826"
echo "links251extra ignored"
echo "paths251 snapshot 28"
echo "paths251 descriptors 112"
echo "paths251extra ignored"
echo "execAdvice251 46925566"
echo "execAdvice251extra ignored"
echo "MADV_RANDOM /mnt/libreoffice/program/libpackage2.so 713204 bytes"
echo "module read hint unavailable"
echo "stockMenu251 36055"
echo "stockMenu251extra ignored"
echo "$PWD $target" >> "$ROOT/targets"
/bin/sleep 0.1
if test "$FAIL" = office; then
    printf '%09000d' 0 >&2
    echo "shutdown diagnostic" >&2
    exit 134
fi''')
    env = dict(ROOT=folder, PATH=folder+':/usr/bin:/bin',HOME=folder,
               SST251_PHASE_MARKS='1',FAIL='')
    expected = 0
    for app,ext in [('writer','odt'),('calc','ods'),('draw','odg')]:
        for mode in ([],['reopen']):
            subprocess.run([media/'exercise251.sh',app,*mode],env=env,check=True,
                           stdout=subprocess.PIPE,timeout=8)
            expected += 1
            cwd,target = map(Path,(root/'targets').read_text().splitlines()[-1].split())
            assert target.read_text()=='blank.'+ext
            assert list(cwd.glob('blank.*'))==([] if mode else [target])
            assert (root/'samples').read_text().splitlines()==['5']*expected
            assert not (cwd/'startup.vmstat').exists()
    if marked:
        for_count = ['unregistered', 'created=0', 'created=60']
        trace = (root/'trace').read_text().splitlines()
        extra = []
        if capture_types:
            extra = ['discovery251 indexed=185', 'typeRead251 standard 2 4175',
                     'urlFields251 185', 'mediaField251 185', 'predicateFields251 185']
        elif 'discovery251' in (recipes/'exercise251.sh').read_text():
            extra = ['discovery251 indexed=185']
        for file, mark, records in (
                ('libuno_cppuhelpergcc3.so.3', b'components251 %s ', ['components251 dispose 131 1048']),
                ('libuno_cppuhelpergcc3.so.3', b'links251 %s ', ['links251 dispose 1963 1963 0 13826']),
                ('soffice.bin', b'paths251 snapshot ', ['paths251 snapshot 28','paths251 descriptors 112'])):
            image = recipes/'libreoffice/program'/file
            if image.is_file() and mark in image.read_bytes():
                extra.extend(records)
        if 'execAdvice251' in (recipes/'exercise251.sh').read_text():
            assert b'execAdvice251 %lu' in (recipes/'libreoffice/program/soffice.bin').read_bytes()
            extra.extend(['execAdvice251 46925566',
                          'MADV_RANDOM /mnt/libreoffice/program/libpackage2.so 713204 bytes',
                          'module read hint unavailable'])
        if 'stockMenu251' in (recipes/'exercise251.sh').read_text():
            assert b'stockMenu251 %u' in (recipes/'libreoffice/program/soffice.bin').read_bytes()
            extra.append('stockMenu251 36055')
        assert trace == [line for state in for_count for _ in range(2)
                         for line in ('drawing251 created=88 possible=249',
                                      f'editdefaults251 {state} possible=60', *extra)], trace
    assert len((root/'reports').read_text().splitlines())==15
    subprocess.run([media/'office-run.sh','writer'],env=env,check=True,stdout=subprocess.PIPE,timeout=8)
    assert (root/'samples').read_text().splitlines()[-1]=='5 6'
    assert (root/'events').read_text().splitlines()==['ready','available','run']*7
    unmarked = dict(env, SST251_PHASE_MARKS='0')
    subprocess.run([media/'office-run.sh','writer'],env=unmarked,check=True,stdout=subprocess.PIPE,timeout=8)
    assert (root/'events').read_text().splitlines()[21:]==['ready','run']
    if selectable:
        def switches():
            return [line.split()[:4] for line in (root/'policy').read_text().splitlines()]
        assert switches()==[['launch251','--norestore','fresh',ext]
                            for ext in ('odt','odt','ods','ods','odg','odg','private:factory/swriter')]
        home=tmp/'lo251suite.1234'
        home.mkdir()
        normal=dict(env,SST251_RECOVERY_MODE='normal',SST251_SESSION_HOME=str(home))
        expected_modes=[]
        for app,ext in [('calc','ods'),('writer','odt'),('draw','odg')]:
            for mode in ([],['reopen']):
                profile='reuse' if expected_modes else 'initialize'
                subprocess.run([media/'exercise251.sh',app,*mode],
                               env=dict(normal,SST251_PROFILE_MODE=profile),check=True,
                               stdout=subprocess.PIPE,timeout=8)
                expected_modes.append(['launch251','--nologo',profile,ext])
        assert switches()[7:]==expected_modes
        for invalid in [dict(env,SST251_RECOVERY_MODE=''),dict(env,SST251_RECOVERY_MODE='bad'),
                        dict(normal,OOO_DISABLE_RECOVERY=''),dict(normal,OOO_DISABLE_RECOVERY='1')]:
            before=(root/'events').read_bytes()
            result=subprocess.run([media/'office-run.sh','writer'],env=invalid,capture_output=True,timeout=8)
            assert result.returncode==2 and (root/'events').read_bytes()==before
        print('Default and normal arguments, shared profile and conflicting flags passed')
    if 'SST251_EGD_MODE' in (recipes/'office-run.sh').read_text():
        managed = dict(env,SST251_EGD_MODE='system',SOLCOMPAT_EGD_SOCKET='/ignored',
                       SST251_PROCESS_DETAIL='1')
        if '"$prng_pid"' in (recipes/'office-run.sh').read_text():
            subprocess.run([media/'office-run.sh','writer'],env=dict(env,SST251_PROCESS_DETAIL='1'),
                           check=True,capture_output=True,timeout=8)
        for app in ('calc','writer','draw'):
            subprocess.run([media/'office-run.sh',app],env=managed,check=True,
                           capture_output=True,timeout=8)
        assert (root/'events').read_text().splitlines()[-9:]==['checked','available','run']*3
        assert all(row.endswith(' system') for row in (root/'policy').read_text().splitlines()[-3:])
        for bad,status in [(dict(managed,FAIL='service'),1),
                           (dict(env,SST251_EGD_MODE=''),2),(dict(env,SST251_EGD_MODE='bad'),2)]:
            targets=(root/'targets').read_bytes()
            events=(root/'events').read_bytes()
            result=subprocess.run([media/'office-run.sh','writer'],env=bad,capture_output=True,timeout=8)
            assert result.returncode==status and targets==(root/'targets').read_bytes()
            assert (root/'events').read_bytes()==events+(b'checked\n' if status==1 else b'')
        print('System EGD probe, socket selection and failure handling passed')
    failed_log = root/'calc-test.failed.log'
    assert not failed_log.exists()
    for failure in ('available','vmstat','office'):
        before = (root/'targets').read_bytes()
        result = subprocess.run([media/'exercise251.sh','calc'],env=dict(env,FAIL=failure),
                                capture_output=True,timeout=8)
        assert result.returncode and 'failed251 calc-test' in (root/'serial').read_text()
        if failure=='office':
            assert failed_log.is_file(), 'missing failed office log'
            assert failed_log.read_bytes() == (b'0'*9000 + b'shutdown diagnostic\n')[-8192:]
            assert 'calc-test.failed.txt' in (root/'reports').read_text().splitlines()
        elif failure=='vmstat':
            assert failed_log.read_bytes().endswith(b'stockMenu251extra ignored\n')
            failed_log.unlink()
        elif failure=='available':
            assert not failed_log.exists()
            assert before == (root/'targets').read_bytes()
    print('Six launches, standalone diagnostics and failure propagation passed')
    # Real New must work without the import fixtures. Conversely an explicitly
    # requested file must never become an untitled document on failure.
    for ext in ('ods','odt','odg'):
        (media/('blank.'+ext)).unlink()
    for app in ('writer','calc','draw'):
        subprocess.run([media/'exercise251.sh',app,'new'],env=env,check=True,
                       capture_output=True,timeout=8)
        assert (root/'reports').read_text().splitlines()[-1] == app+'-new.txt'
        assert switches()[-1]==['launch251','--norestore','fresh','private:factory/s'+app]
    # An ordinary session must not require a diagnostic program or write a
    # serial receipt. Use an existing relative path with whitespace too.
    if '3>>activity251' in (recipes/'office-run.sh').read_text():
        subprocess.run([media/'exercise251.sh','writer','new'],env=dict(env,SST251_UNO='1'),
                       check=True,capture_output=True,timeout=8)
        cwd = Path((root/'targets').read_text().splitlines()[-1].split()[0])
        assert sorted((cwd/'activity251').read_text().splitlines()) == [
            'uno251 1 plain test.Service', 'uno251 end 1', 'uno251 tick 1']
        assert 'uno251' not in (cwd/'log').read_text()
        assert 'tree251 key /org.openoffice.Office.Writer/Cursor\n' in (cwd/'log').read_text()
    (media/'watch251').unlink()
    samples=(root/'samples').read_bytes()
    receipt=(root/'policy').read_bytes()
    doc=tmp/'existing file.odt'
    doc.write_text('existing')
    for args,target in [([], 'private:factory/swriter'),
                        (['writer'], 'private:factory/swriter'),
                        (['calc'], 'private:factory/scalc'),
                        (['draw'], 'private:factory/sdraw'),
                        (['reopen',doc.name],str(doc))]:
        subprocess.run([media/'office-run.sh',*args],env=unmarked,cwd=tmp,check=True,
                       capture_output=True,timeout=8)
        cwd,actual=(root/'targets').read_text().splitlines()[-1].split(' ',1)
        if args and args[0]=='reopen':
            assert Path(actual).is_absolute() and Path(actual).samefile(doc), (actual,target)
        else:
            assert actual==target, (actual,target)
        assert not list(Path(cwd).glob('blank.*'))
        assert not any((Path(cwd)/f).exists() for f in ('watch.err','process.log','watch.done'))
    assert (root/'samples').read_bytes()==samples and (root/'policy').read_bytes()==receipt
    before=(root/'targets').read_bytes()
    subprocess.run([media/'office-run.sh','version'],env=unmarked,check=True,capture_output=True,timeout=8)
    assert (root/'events').read_text().splitlines()[-1]=='version'
    for args in (['reopen','missing.odt'],['reopen'],['fixture-draw'],['draw','bad'],['base'],['']):
        result=subprocess.run([media/'office-run.sh',*args],env=unmarked,cwd=tmp,capture_output=True,timeout=8)
        assert result.returncode and before==(root/'targets').read_bytes()
    print('Untitled documents, optional monitoring, explicit files and missing inputs passed')

    if (recipes/'cde251').is_dir():
        # Run the actual registration script twice with a private CDE home.
        home = root/'CDE user'
        cde = recipes.resolve()/'cde251'
        desktop = (cde/'open.sh').read_text().replace('/mnt/cde251',str(cde))
        desktop = desktop.replace('/export/home/lo37/cde251',str(cde))
        desktop = desktop.replace('/mnt/',str(media)+'/').replace('/usr/dt/bin/',str(root)+'/')
        script(root/'dtaction', 'test "$1" = ReloadActions')
        script(root/'dtfile', 'test "$1" = -folder && test -d "$2" && echo "$2" > "$ROOT/folder"')
        session = dict(unmarked, HOME=str(home), DISPLAY=':0')
        def register(*options):
            env = session if not options else {k:v for k,v in session.items() if k!='DISPLAY'}
            return subprocess.run(['bash','-c',desktop,'open.sh',*options],env=env,capture_output=True,timeout=8)
        assert register('--invalid').returncode and not home.exists()
        register('--install').check_returncode()
        group = home/'.dt/appmanager/LibreOffice'
        assert group.is_dir() and not (root/'folder').exists()
        for _ in range(2):
            register().check_returncode()
        folder = Path((root/'folder').read_text().strip())
        definitions = home/'.dt/types/sunstorm-office.dt'
        panel = definitions.with_suffix('.fp')
        assert folder==group and not panel.exists()
        register('--install-panel').check_returncode()
        register('--install-panel').check_returncode()
        main,children = panel.read_text().split('SUBPANEL SunstormEditors\n')
        assert main.startswith('CONTROL SunstormLibreOffice\n')
        def properties(block):
            return dict(line.split() for line in block.splitlines() if line.startswith(' '))
        prefix='/export/home/lo37/cde251/'
        assert properties(main)==dict(TYPE='icon',CONTAINER_NAME='Top',CONTAINER_TYPE='BOX',
                                     POSITION_HINTS='14',ICON=prefix+'LoSuite.m.pm',
                                     LABEL='LibreOffice',PUSH_ACTION='LoSuite')
        sub,*buttons=children.split('CONTROL ')
        assert properties(sub)==dict(CONTAINER_NAME='SunstormLibreOffice',TITLE='LibreOffice')
        assert len(buttons)==3
        actions = definitions.read_text().split('ACTION ')[1:]
        suite, = [a for a in actions if a.startswith('LoSuite\n')]
        assert 'EXEC_STRING /usr/dt/bin/dtfile -folder $HOME/.dt/appmanager/LibreOffice\n' in suite
        assert len(actions)==4 and len(list(folder.iterdir()))==3
        for app in ('Writer', 'Calc', 'Draw'):
            name = 'Lo'+app
            assert os.access(folder/name,os.X_OK) and not (folder/name).stat().st_size
            action, = [a for a in actions if a.startswith(name+'\n')]
            fields = dict(line.strip().split(' ',1) for line in action.splitlines() if line.startswith(' '))
            assert fields['LABEL']==app and fields['ICON']=='/mnt/cde251/'+name+'.m.pm'
            button, = [b for b in buttons if b.startswith('Sunstorm'+app+'\n')]
            props = properties(button)
            assert props==dict(TYPE='icon', CONTAINER_NAME='SunstormEditors', CONTAINER_TYPE='SUBPANEL',
                               POSITION_HINTS=str(1+('Writer','Calc','Draw').index(app)),
                               ICON=prefix+name+'.m.pm',LABEL=app,PUSH_ACTION=name)
            accent = {'Writer':'#0063B1','Calc':'#309048','Draw':'#ED8733'}[app]
            for suffix,size in [('t',16),('m',32),('l',48)]:
                xpm = (cde/(name+'.'+suffix+'.pm')).read_text().splitlines()
                assert xpm[2:6]==[f'"{size} {size} 3 1",','"  c None",',
                                  f'". c {accent}",','"# c #FAFAFA",']
                pixels = [line.split('"')[1] for line in xpm[6:] if line.startswith('"')]
                assert len(pixels)==size and all(len(row)==size for row in pixels)
                assert set(''.join(pixels))==set(' .#')
                assert sum(row.count('#') for row in pixels)>=size*size//10
            command = fields['EXEC_STRING'].split()
            assert command==['/bin/ksh','/mnt/office-run.sh',app.lower()]
            subprocess.run([media/'office-run.sh',command[-1]],env=unmarked,cwd=tmp,
                           check=True,capture_output=True,timeout=8)
            assert (root/'targets').read_text().splitlines()[-1].endswith(' private:factory/s'+app.lower())
        panel.write_text('user panel')
        register('--install').check_returncode()
        register().check_returncode()
        assert panel.read_text()=='user panel'
        assert register('--install-panel').returncode and panel.read_text()=='user panel'
        panel.write_bytes((cde/'office.fp').read_bytes())
        definitions.write_text('user action')
        assert register().returncode and definitions.read_text()=='user action'
        print('CDE registration, 8-bit icons, editor targets and action conflicts passed')
