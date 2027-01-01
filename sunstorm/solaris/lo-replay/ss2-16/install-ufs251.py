# SPDX-License-Identifier: MPL-2.0
"""Install only in a fresh private setup guest with a focused root terminal."""
from pathlib import Path
import secrets
import subprocess
import sys
import time

here = Path(__file__).resolve().parent
steps = (
    ('terminal', '/bin/true', 30),
    # CDE can accept keyboard input before vold has mounted the CD.
    # Poll only the read-only file. Never retry a mutation after failure.
    ('media', 'for i in 1 2 3 4 5 6 7 8 9 10; do test -r /cdrom/cdrom0/office.tar && break; sleep 2; done; test -r /cdrom/cdrom0/office.tar', 45),
    ('extract', 'cd /export/home && test ! -d lo37 && tar xf /cdrom/cdrom0/office.tar', 540),
    ('mount', 'mount -F lofs -o ro /export/home/lo37 /mnt', 30),
    ('fonts', '/bin/ksh /mnt/font-setup251.sh install >/dev/cua/a', 540),
    ('applications', '/bin/ksh /mnt/cde251/open.sh --install', 30),
    ('unmount', 'cd / && umount /mnt && sync', 60),
)


def command(line, marker):
    return f'{line} && echo {marker}ok >/dev/cua/a || echo {marker}err >/dev/cua/a\n'


def keys(vm, line):
    subprocess.run([sys.executable, here/'keys.py', vm, line, '1'], check=True)


def install(vm, send=keys, *, panel=False):
    if (vm/'test-mode.txt').read_text().splitlines() != ['ram_MiB=64','role=ui-development']:
        raise ValueError('expected a 64 MiB setup guest without a disk cap')
    if any((vm/name).exists() for name in ('phase52','text-profile251.json','reads.trace')):
        raise ValueError('refusing to install in a traced guest')
    serial = vm/'serial.log'
    nonce = secrets.token_hex(4)
    for index,(stage, line, timeout) in enumerate(steps):
        if panel and stage=='applications':
            line += '-panel'
        marker = f'lo{nonce}{index}'
        start = serial.stat().st_size
        send(vm, command(line, marker))
        deadline = time.monotonic()+timeout
        with serial.open('rb') as stream:
            stream.seek(start)
            pending = b''
            while True:
                pending += stream.read()
                lines = pending.split(b'\n')
                pending = lines.pop()
                for response in lines:
                    response = response.rstrip(b'\r')
                    if response == (marker+'err').encode():
                        if stage=='media' and send is keys:
                            # Keep only output from the media query, never the login transcript.
                            end = marker+'done'
                            pos = serial.stat().st_size
                            send(vm,'ls -ld /cdrom /cdrom/* /cdrom/cdrom0/* >/dev/cua/a; echo '+end+' >/dev/cua/a\n')
                            with serial.open('rb') as query:
                                query.seek(pos)
                                data=query.read(4096)
                                if end.encode() in data:
                                    print('CD paths:',data.split(end.encode())[0],file=sys.stderr)
                        raise RuntimeError('guest command failed at '+stage)
                    if response == (marker+'ok').encode():
                        break
                else:
                    if time.monotonic() >= deadline:
                        raise TimeoutError('no fresh serial acknowledgement at '+stage)
                    time.sleep(1)
                    continue
                break
        print(stage, 'acknowledged', flush=True)
    send(vm, 'halt\n')
    print('Halt requested. Check firmware stop and verify the offline UFS inventory.')


if __name__ == '__main__':
    guest = Path(sys.argv[1]).resolve()
    if guest.parent != Path('/private/tmp') or not guest.name.startswith('lo-ss2.') or not (guest/'monitor').is_socket():
        raise ValueError('expected a private lo-ss2 guest monitor')
    if sys.argv[2:] not in ([], ['--panel']):
        raise ValueError('expected an optional --panel after the guest directory')
    install(guest, panel=bool(sys.argv[2:]))
