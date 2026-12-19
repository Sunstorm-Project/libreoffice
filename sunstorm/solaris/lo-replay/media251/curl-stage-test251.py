"""Exercise initial and repeated bridge staging without modifying the input package."""
from pathlib import Path
import runpy
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('curl-stage251.py')))
source = Path(sys.argv[1]).resolve()
bridge = source/'lo_curl.so.4'
clients = api['transfer_clients'](source)
old, new = api['old'], api['new']
stage = api['stage']
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    original = work/'original'
    root = work/'stage'
    original.mkdir()
    root.mkdir()
    for name in clients:
        path = source/name
        (offset, dependency), = api['parse'](path)[0]
        data = path.read_bytes()
        assert data[offset:offset+len(old)] == dependency
        (original/name).write_bytes(data[:offset]+old+data[offset+len(old):])
        (root/name).symlink_to(original/name)
    broken = work/'missing-symbol.so'
    broken.write_bytes(bridge.read_bytes().replace(b'curl_easy_init', b'curl_easy_inix'))
    try:
        stage(root, broken)
    except ValueError:
        pass
    else:
        raise AssertionError('accepted missing curl_easy_init')
    assert all((root/name).is_symlink() for name in clients)
    stage(root, bridge)
    inode = {name: (root/name).stat().st_ino for name in clients}
    stage(root, root/new.decode())
    assert inode == {name: (root/name).stat().st_ino for name in clients}
    # Reproduce a Weld build replacing just the already-staged shared core.
    (root/clients[0]).write_bytes((original/clients[0]).read_bytes())
    stage(root, root/new.decode())
    for name in clients:
        (offset, dep), = api['parse'](original/name)[0]
        assert dep == old
        before = (original/name).read_bytes()
        assert (root/name).read_bytes() == before[:offset]+new+before[offset+len(old):]
    print('verified initial, repeated and mixed-client staging')
