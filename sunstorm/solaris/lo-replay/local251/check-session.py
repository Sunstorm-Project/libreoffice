# SPDX-License-Identifier: MPL-2.0
"""Mac-only lifecycle test with simulated monitors and no Solaris or QEMU."""
import os
from pathlib import Path
import shutil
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
(Path(sys.argv[1])/'screen.ppm').write_text('Program terminated')
""")
    (ss2/'package-ufs251.py').write_text("""import sys
from pathlib import Path
if '--iso' in sys.argv:
    Path(sys.argv[-1]).touch()
""")
    for name in ('control_inventory251.py','ufs-map251.py'):
        (ss2/name).touch()
    shutil.copyfile(here.parent/'ss2-16/control-results251.py',ss2/'control-results251.py')
    (ss2/'exercise-session251.py').write_text("""import os,sys
from pathlib import Path
assert sys.argv[-2]=='--fixture' and Path(sys.argv[-1]).is_file()
with (Path(os.environ['SIM'])/'apps').open('a') as log:
    print(sys.argv[2], file=log)
if sys.argv[2] == os.environ['FAIL_AT']:
    sys.exit(17)
""")
    missing = subprocess.run(['bash',harness/'test.sh',root,cache,'test'],capture_output=True)
    assert missing.returncode and b'Missing private SS2' in missing.stderr
    assert not list(cache.glob('session.*')) and not (root/'paths').exists()
    (lab/'private').mkdir(mode=0o700)
    (lab/'private/ss2-root').write_text('simulation')
    for fail, status, expected in [('',0,['writer','calc','draw']),('calc',17,['writer','calc','draw'])]:
        env = dict(os.environ, PATH=str(tools)+':'+os.environ['PATH'], SIM=str(root), FAIL_AT=fail)
        result = subprocess.run(['bash',harness/'test.sh',root,cache,'test'],env=env)
        assert result.returncode == status, result.returncode
        assert (root/'apps').read_text().splitlines() == expected
        for app in expected:
            assert int((cache/'latest-test'/(app+'.status')).read_text()) == (17 if app==fail else 0)
        paths = (root/'paths').read_text().splitlines()
        assert len(paths) == len(expected)+1
        assert not any(Path(path).exists() for path in paths)
        assert not list(cache.glob('session.*'))
        assert (cache/'latest-test/coverage.jsonl').is_file()
        assert not (cache/'latest-test/coverage.partial').exists()
        assert not (cache/'latest-test/suite.iso').exists()
        assert not (cache/'latest-test/package').exists()
        assert int((cache/'latest-test/status').read_text()) == status
        for name in ('paths','apps'):
            (root/name).unlink()
    assert (cache/'previous-test/status').read_text().strip() == '0'
print('Simulated session success, failure propagation, retention and owned disk cleanup passed')
