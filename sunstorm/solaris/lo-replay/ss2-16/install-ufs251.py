# SPDX-License-Identifier: MPL-2.0
"""Prepare private setup and editor guests from a focused terminal."""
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
    acknowledged(vm,send,steps,panel)
    send(vm, 'halt\n')
    print('Halt requested. Check firmware stop and verify the offline UFS inventory.')


editor_steps = tuple((stage,None,timeout) for stage,timeout in (
    ('terminal',30), ('pointer',30), ('mount',45), ('office',30)))


def editor(vm,send=keys):
    mode=(vm/'test-mode.txt').read_text().splitlines()
    if mode!=['ram_MiB=64','role=ui-development','disk_bytes_per_second=4194304']:
        raise ValueError('expected the capped 64 MiB editor guest')
    acknowledged(vm,send,editor_steps)


def acknowledged(vm,send,commands,panel=False):
    serial = vm/'serial.log'
    for index,(stage, line, timeout) in enumerate(commands):
        # Poll only the empty terminal. Every action after this point
        # (including mount, installation and launch) gets one attempt.
        attempts = 2 if stage == 'terminal' else 1
        for attempt in range(attempts):
            try:
                exchange(vm,send,commands,panel,index,stage,line,timeout,serial)
                break
            except TimeoutError as exc:
                if attempt + 1 == attempts:
                    raise
                print(exc, 'polling terminal with a fresh nonce', file=sys.stderr, flush=True)


def exchange(vm,send,commands,panel,index,stage,line,timeout,serial):
    nonce = secrets.token_hex(4)
    if panel and stage=='applications':
        line += '-panel'
    marker = f'lo{nonce}{index}'
    start = serial.stat().st_size
    if stage == 'terminal':
        # Opening dtterm does not mean the shell has focus yet. Send
        # Return first, then a short read-only probe. Delimit the
        # response even if boot messages left an incomplete serial line.
        send(vm, '\n')
        send(vm, f'echo {marker}ok >/dev/cua/a\n')
    elif commands is editor_steps:
        send(vm,f'/bin/ksh /export/home/lo37/session251.sh {stage} {marker}\n')
    else:
        send(vm, command(line, marker))
    deadline = time.monotonic()+timeout
    with serial.open('rb') as stream:
        stream.seek(start)
        pending = b''
        lengths = []
        while True:
            pending += stream.read()
            lines = pending.split(b'\n')
            pending = lines.pop()
            for response in lines:
                response = response.rstrip(b'\r')
                if len(lengths)<8:
                    lengths.append(len(response))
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
                    if commands is editor_steps:
                        stream.seek(start)
                        print('Setup diagnostic:',stream.read(1024),file=sys.stderr)
                    raise RuntimeError('guest command failed at '+stage)
                if response == (marker+'ok').encode():
                    break
            else:
                if time.monotonic() >= deadline:
                    count = stream.tell() - start
                    raise TimeoutError(f'no fresh serial acknowledgement at {stage} '
                                       f'({count} new bytes, lines {lengths}, {len(pending)} unterminated)')
                time.sleep(1)
                continue
            break
    print(stage, 'acknowledged', flush=True)


if __name__ == '__main__':
    guest = Path(sys.argv[1]).resolve()
    if guest.parent != Path('/private/tmp') or not guest.name.startswith('lo-ss2.') or not (guest/'monitor').is_socket():
        raise ValueError('expected a private lo-ss2 guest monitor')
    if sys.argv[2:]==['--editor']:
        editor(guest)
    elif sys.argv[2:] in ([], ['--panel']):
        install(guest, panel=bool(sys.argv[2:]))
    else:
        raise ValueError('expected --editor or an optional --panel after the guest directory')
