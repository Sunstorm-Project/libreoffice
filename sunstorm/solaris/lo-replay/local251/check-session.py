# SPDX-License-Identifier: MPL-2.0
"""Mac-only lifecycle test with simulated monitors and no Solaris or QEMU."""
import os
from pathlib import Path
import shutil
import json
import runpy
from unittest.mock import patch
import subprocess
import tempfile

here = Path(__file__).resolve().parent


def script(path, text):
    path.write_text('#!/bin/bash\nset -eu\n' + text)
    path.chmod(0o700)


with tempfile.TemporaryDirectory() as scratch:
    root = Path(scratch).resolve()
    tools = root/'tools'
    cache = root/'work/lo-runs/local251'
    lab = root/'work/ss2-lab'
    harness = root/'local251'
    ss2 = root/'ss2-16'
    assembly = root/'work/lo-assembly'
    for path in (tools, cache/'package/tree', lab, harness, ss2, assembly,
                 root/'assessment/lo-replay/ss2-16'):
        path.mkdir(parents=True)
    fixture = 'tdf120731.odt'
    shutil.copyfile(Path.home()/'development/sunstorm/work/lo-assembly'/fixture, assembly/fixture)
    shutil.copyfile(here/'quit.py',harness/'quit.py')
    shutil.copyfile(here/'test.sh',harness/'test.sh')
    shutil.copyfile(here.parent/'ss2-16/session251.sh',ss2/'session251.sh')
    (cache/'package/SHA256SUMS').touch()
    script(lab/'qemu-system-sparc-ss2','exit 99')
    (lab/'desklogin.py').write_text("monitor = 'desk.sock'\n")
    script(tools/'qemu-img','test "$1" = check')
    script(tools/'tesseract','cat "$1"')
    script(ss2/'boot.sh',"""test "$SS2_TEST_RAM" = 64
if [[ -n "${SS2_UFS_BASE:-}" ]]; then
    test -f "$SS2_UFS_BASE" && test "$SS2_DISK_CAP" = 4
else
    test -f "$SS2_ISO"
fi
vm=$(mktemp -d /private/tmp/lo-ss2.XXXXXX)
echo "$vm" >>"$SIM/paths"
echo "$vm"
exec python3 "$SIM/monitor.py" "$vm/root.qcow2"
""")
    (root/'monitor.py').write_text("""import socket,sys
from pathlib import Path
disk = Path(sys.argv[1])
vm = disk.parent
with socket.socket(socket.AF_UNIX) as s:
    s.settimeout(40)
    try:
        s.bind(str(vm/'monitor'))
    except OSError:
        vm.rmdir()
        raise
    disk.touch()
    (vm/'screen.ppm').write_text('Type b (boot)')
    s.listen()
    conn,_ = s.accept()
    with conn:
        conn.sendall(b'(qemu) ')
        assert conn.recv(100) == b'quit\\n'
""")
    (ss2/'keys.py').write_text("""import sys
from pathlib import Path
vm = Path(sys.argv[1])
line = sys.argv[2]
if line.startswith('b disk'):
    (vm/'screen.ppm').write_text('user name')
elif line.startswith('root'):
    (vm/'screen.ppm').write_text('password File Manager')
else:
    (vm/'serial.log').write_text(line.split('echo ')[1].split()[0])
""")
    (ss2/'mouse.py').write_text("""import sys
from pathlib import Path
if 'sendkey ctrl-t' in sys.argv:
    (Path(sys.argv[1])/'screen.ppm').write_text('Terminal')
""")
    (ss2/'install-ufs251.py').write_text("""import sys
from pathlib import Path
if sys.argv[2]=='--editor':
    (Path(sys.argv[1])/'ready').touch()
else:
    assert sys.argv[2]=='--panel'
    (Path(sys.argv[1])/'screen.ppm').write_text('Program terminated')
""")
    (ss2/'package-ufs251.py').write_text("""import sys
from pathlib import Path
if '--iso' in sys.argv:
    Path(sys.argv[-1]).touch()
""")
    for name in ('control_inventory251.py','ufs-map251.py','check-cells251.py','live-toolbar251.py','visual-nav251.py','menu-observations251.py'):
        (ss2/name).touch()
    shutil.copyfile(here.parent/'ss2-16/control-results251.py',ss2/'control-results251.py')
    (ss2/'exercise-session251.py').write_text("""import os,sys
from pathlib import Path
assert (Path(sys.argv[1])/'ready').is_file()
assert sys.argv[-2]=='--fixture' and Path(sys.argv[-1]).is_file()
drivers=Path(sys.argv[3]).parent/'drivers'
assert Path(__file__).parent==drivers and (drivers/'SHA256SUMS').is_file()
if sys.argv[2]=='writer':
    (Path(os.environ['SIM'])/'ss2-16/live-toolbar251.py').write_text('changed during run')
assert not (drivers/'live-toolbar251.py').read_text()
with (Path(os.environ['SIM'])/'apps').open('a') as log:
    print(sys.argv[2], file=log)
if os.environ['FAIL_AT']=='continue' and sys.argv[2]=='writer':
    flag=Path(sys.argv[3])
    if not flag.exists():
        flag.mkdir()
        (flag/'failed.path').write_text(sys.argv[1])
        sys.exit(75)
    old=Path((flag/'failed.path').read_text())
    assert not old.exists() and old!=Path(sys.argv[1])
if sys.argv[2] == os.environ['FAIL_AT']:
    sys.exit(17)
""")
    missing = subprocess.run(['bash',harness/'test.sh',root,cache,'test'],capture_output=True)
    assert missing.returncode and b'Missing private SS2' in missing.stderr
    assert not list(cache.glob('session.*')) and not (root/'paths').exists()
    (lab/'private').mkdir(mode=0o700)
    (lab/'private/ss2-root').write_text('simulation')
    for fail, status, expected in [
            ('continue',75,['writer','writer','calc','draw']),
            ('',0,['writer','calc','draw']),('calc',17,['writer','calc','draw'])]:
        (ss2/'live-toolbar251.py').write_text('')
        env = dict(os.environ, PATH=str(tools)+':'+os.environ['PATH'], SIM=str(root), FAIL_AT=fail)
        result = subprocess.run(['bash',harness/'test.sh',root,cache,'test'],env=env)
        assert result.returncode == status, result.returncode
        assert (root/'apps').read_text().splitlines() == expected
        for app in expected:
            assert int((cache/'latest-test'/(app+'.status')).read_text()) == (75 if fail=="continue" and app=="writer" else 17 if app==fail else 0)
        if fail=='continue':
            assert (cache/'latest-test/writer-2-session.log').exists()
            assert (cache/'latest-test/writer-session.log').exists()
        paths = (root/'paths').read_text().splitlines()
        assert len(paths) == len(expected)+1
        assert not any(Path(path).exists() for path in paths)
        assert not list(cache.glob('session.*'))
        assert (cache/'latest-test/coverage.jsonl').is_file()
        assert not (cache/'latest-test/drivers/live-toolbar251.py').read_text()
        assert (ss2/'live-toolbar251.py').read_text()=='changed during run'
        assert not (cache/'latest-test/coverage.partial').exists()
        assert not (cache/'latest-test/suite.iso').exists()
        assert not (cache/'latest-test/package').exists()
        assert int((cache/'latest-test/status').read_text()) == status
        for name in ('paths','apps'):
            (root/name).unlink()
    assert (cache/'previous-test/status').read_text().strip() == '0'
print('Simulated session success, failure propagation, retention and owned disk cleanup passed')

# Drive the real case scheduler with only the editor processes and disk
# inspection replaced. Fail in the middle, never repeat the failed action.
with tempfile.TemporaryDirectory() as scratch:
    root=Path(scratch)
    vm=root/'first'
    replacement=root/'next'
    output=root/'calc'
    receipt=root/'receipt'
    inventory=root/'controls'
    vm.mkdir()
    replacement.mkdir()
    receipt.write_text('verified')
    inventory.write_text('fixture')
    suite=runpy.run_path(str(here.parent/'ss2-16/exercise-session251.py'))
    fn=suite['run']
    calls=[]
    def execute(command,**kw):
        case=Path(command[-5] if '--choosers' in command else command[-4]).name
        calls.append((command[3],case))
        return subprocess.CompletedProcess(command,1 if case=='selectors' else 0)
    class Proof:
        package='a'
        inventory='b'
        def __init__(self,*args):
            pass
    def start(guest):
        fn(guest,'calc',output,root,inventory,receipt)
    def reject(guest):
        try:
            start(guest)
        except ValueError:
            return
        raise AssertionError('invalid resume accepted')
    with patch.dict(fn.__globals__,verify=lambda *a:None), \
         patch.object(runpy,'run_path',return_value={'Evidence':Proof}), \
         patch.object(subprocess,'run',execute):
        try:
            start(vm)
        except SystemExit as ex:
            assert ex.code==75
        else:
            raise AssertionError('child failure lost')
        reject(vm)
        reject(replacement)
        vm.rmdir()
        inventory.write_text('mutated')
        reject(replacement)
        inventory.write_text('fixture')
        receipt.write_text('mutated')
        reject(replacement)
        receipt.write_text('verified')
        start(replacement)
        reject(replacement)
    expected=[case for case,_,_ in suite['plan']('calc')]
    assert calls==[(vm if i<2 else replacement,c) for i,c in enumerate(expected)]
    log=[json.loads(row) for row in (output/'session.jsonl').read_text().splitlines()]
    assert [row['case'] for row in log if 'error' in row]==['selectors']
    assert [row['case'] for row in log if row.get('returned')]==expected[:1]+expected[2:]
print('Verified exact resume, guest retirement, receipt and inventory validation')

# Check the exact command lines against every driver's argument parser.
# Stop before constructing a desktop. No monitor or guest is involved.
import argparse
import sys
class Parsed(Exception):
    pass
parse=argparse.ArgumentParser.parse_args
def capture(parser,*args,**kw):
    raise Parsed(parse(parser,*args,**kw))
with tempfile.TemporaryDirectory() as scratch:
    root=Path(scratch)
    vm=root/'guest'
    vm.mkdir()
    fixture=root/'fixture'
    receipt=root/'receipt'
    inventory=root/'controls'
    for item in (fixture,receipt,inventory):
        item.touch()
    icons=root/'icons'
    def exercise(command,**kwargs):
        argv=[str(v) for v in command[2:]]
        with patch.object(sys,'argv',argv),patch.object(argparse.ArgumentParser,'parse_args',capture):
            try:
                runpy.run_path(argv[0],run_name='__main__')
            except Parsed as ex:
                args=ex.args[0]
                assert args.vm==vm and args.icons==icons
                assert args.output==output/cases.pop(0)
                assert getattr(args,'app',app)==app
                if hasattr(args,'inventory'):
                    assert args.inventory==inventory and args.receipt==receipt
                if hasattr(args,'choosers'):
                    assert args.choosers and args.workspace_three and args.package==root/'package/tree'
            else:
                raise AssertionError(argv[0])
        return subprocess.CompletedProcess(command,0)
    real_run=runpy.run_path
    def resolve(path,*a,**kw):
        if Path(path).name=='control-results251.py':
            return {'Evidence':Proof}
        return real_run(path,*a,**kw)
    with patch.dict(fn.__globals__,verify=lambda *a:None),patch.object(runpy,'run_path',resolve),patch.object(subprocess,'run',exercise):
        for app in ('writer','calc','draw'):
            output=root/app
            cases=[c for c,_,_ in suite['plan'](app)]
            assert cases[-1]=='front-panel' and len(cases)==len(set(cases))
            fn(vm,app,output,icons,inventory,receipt,fixture)
            assert not cases
print('All scheduled editor driver arguments verified')
