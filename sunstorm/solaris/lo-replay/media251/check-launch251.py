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
        script(media/name,text)
    script(root/'swap','echo swap')
    script(root/'uuencode','test -s "$1" || exit 8; echo "$2" >> "$ROOT/reports"')
    script(root/'vmstat','''echo "$*" >> "$ROOT/samples"
if test "$FAIL" = vmstat; then exit 1; fi
echo sample
if test "$#" = 1; then exec /bin/sleep 20; fi''')
    script(root/'sleep','exit 0')
    (base/'start-prng.sh').write_text('echo ready >> "$ROOT/events"\n')
    script(media/'watch251','''if test "$1" = --available; then
    test "$FAIL" != available || exit 7
    echo available >> "$ROOT/events"
    echo available251 4096 4096 1024
    exit 0
fi
echo row
echo "$$ 0" >watch.done''')
    script(base/'soffice.bin','''target="${!#}"
test -s "$target" || exit 7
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
echo "$PWD $target" >> "$ROOT/targets"
/bin/sleep 0.1
test "$FAIL" != office || exit 5''')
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
    for failure in ('available','vmstat','office'):
        before = (root/'targets').read_bytes()
        result = subprocess.run([media/'exercise251.sh','calc'],env=dict(env,FAIL=failure),
                                capture_output=True,timeout=8)
        assert result.returncode and 'failed251 calc-test' in (root/'serial').read_text()
        if failure=='available':
            assert before == (root/'targets').read_bytes()
    print('Six launches, standalone diagnostics and failure propagation passed')
