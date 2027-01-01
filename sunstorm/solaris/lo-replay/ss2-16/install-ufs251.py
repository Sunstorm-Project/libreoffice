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


def media_script():
    # Generate only the declared actions. A lost keystroke must not turn
    # one operation into another. Check the stage number in the receipt.
    lines=['# SPDX-License-Identifier: MPL-2.0','[ "$#" = 2 ] || exit 2',
           'case "$2" in lo?????????) ;; *) exit 2 ;; esac',
           'case "$2" in *[!a-z0-9]*) exit 2 ;; esac',
           'exec 3>/dev/cua/a || exit 1', 'perform() {', 'case "$1:$2" in']
    for index,(stage,line,_) in enumerate(steps):
        if stage=='terminal':
            continue
        lines.append(f'{stage}:lo????????{index}) {line} ;;')
        if stage=='applications':
            lines.append(f'panel:lo????????{index}) {line}-panel ;;')
    lines.extend(['*) return 2 ;;','esac','}',
                  'if perform "$1" "$2"; then echo "${2}ok" >&3',
                  'else echo "${2}err" >&3; exit 1; fi',''])
    return '\n'.join(lines).encode('ascii')


def command(stage, marker):
    return f'/bin/ksh /cdrom/cdrom0/setup.sh {stage} {marker}\n'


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
        # Poll only the empty terminal and read-only CD. Every mutation
        # including mount, installation and launch gets one attempt.
        attempts = 2 if stage in ('terminal','media') else 1
        for attempt in range(attempts):
            try:
                exchange(vm,send,commands,panel,index,stage,line,timeout,serial)
                break
            except TimeoutError as exc:
                if attempt + 1 == attempts:
                    raise
                print(exc, 'polling',stage,'with a fresh nonce', file=sys.stderr, flush=True)


def exchange(vm,send,commands,panel,index,stage,line,timeout,serial):
    nonce = secrets.token_hex(4)
    marker = f'lo{nonce}{index}'
    start = serial.stat().st_size
    if stage == 'terminal':
        # Opening dtterm does not mean the shell has focus yet. Send
        # Return first, then a short read-only probe.
        send(vm, '\n')
        send(vm, f'echo {marker}ok >/dev/cua/a\n')
    elif commands is editor_steps:
        send(vm,f'/bin/ksh /export/home/lo37/session251.sh {stage} {marker}\n')
    else:
        send(vm, command('panel' if panel and stage=='applications' else stage, marker))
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
