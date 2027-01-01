# SPDX-License-Identifier: MPL-2.0
"""Exercise the real upload launcher with no Docker client or daemon available."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
worker_id = 'd' * 64
seed = 'sst-lo-baseline-743'
mounts = dict(src=seed, opt=seed, seed=seed, inputs='sst-lo-inputs-743',
              sdk='sst-lo-1215-sdk-bccdc4', build='sst-lo-cache-743',
              stage='sst-lo-stage-743', tmp='a'*64, out='b'*64)
worker = dict(
    Name='/sst-lo-worker251', Id=worker_id, State=dict(Status='running'),
    Image='sha256:02fd3bb9a8600e4facc87eea6bec977c92912b63e5645e6d0da055df160874ea',
    Config=dict(Labels={'sunstorm.lo': 'worker251-v1'},
                Env=['BASELINE=87b40a7a9305d777d1b776909c8dd3f1cf8ad6272905bcc86ac3b7ebf042cc60']),
    HostConfig=dict(NetworkMode='none', ReadonlyRootfs=True, Privileged=False, AutoRemove=False,
                    Mounts=[dict(Target='/'+p, VolumeOptions=dict(Subpath=p) if p in ('src','opt')
                                 else dict(NoCopy=True)) for p in ('src','opt','tmp','out')]),
    Mounts=[dict(Destination='/'+p, Type='volume', Name=v, RW=p in ('build','stage','tmp','out'))
            for p,v in mounts.items()])

with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    # Use a private PATH so docker always resolves to the recorder.
    for name, binary in [('cat','/bin/cat'), ('dirname','/usr/bin/dirname'), ('python3',sys.executable)]:
        (tmp/name).symlink_to(binary)
    docker = tmp/'docker'
    docker.write_text("""#!/bin/bash
set -eu
echo "$1" >> "$log"
case "$1" in
  inspect)
    [[ "$*" == 'inspect --type container sst-lo-worker251' ]]
    [[ "$state" != missing ]] || exit 1
    echo "$record" ;;
  exec)
    [[ "$2" == -i && "$3" == "$id" ]]
    [[ "${*:4:5}" == 'flock -n -E 75 /build/.worker251.lock' ]]
    [[ "${13}" == "$mode" && "${14}" == "$pin" ]]
    [[ "$state" != busy ]] || exit 75
    cat ;;
  *) exit 99 ;;
esac
""")
    docker.chmod(0o700)
    log = tmp/'calls'
    for mode in ('build','full','placement','verify'):
        pin = 'f'*64 if mode in ('full','placement') else ''
        args = [mode,pin] if pin else ([mode] if mode=='verify' else [])
        payload = b'' if mode=='verify' else b'archive\x00\xff\n'
        for state in ('running','missing','exited','incompatible','busy'):
            log.write_text('')
            data = dict(worker)
            if state == 'exited':
                data['State'] = dict(Status=state)
            if state == 'incompatible':
                data['Mounts'] = worker['Mounts'][:-1]
            env = dict(PATH=folder, log=str(log), record=json.dumps([data]),
                       mode=mode, pin=pin, id=worker_id, state=state)
            result = subprocess.run(['/bin/bash',here/'worker.sh',*args],input=payload,
                                    env=env,capture_output=True)
            expected = ['inspect','exec'] if state in ('running','busy') else ['inspect']
            assert log.read_text().splitlines()==expected, (mode,state,log.read_text(),result.stderr)
            assert result.returncode==dict(running=0,busy=75).get(state,1), (mode,state,result)
            assert result.stdout==(payload if state=='running' else b''), (mode,state)
print('All four request modes reuse the running worker or fail without creating or starting one')
