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
