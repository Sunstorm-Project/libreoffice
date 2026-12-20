"""Log macOS emulator counters alongside symbol-io.tsv without touching the guest."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import time


def sample(pid):
    start = time.monotonic_ns()
    stamp = time.time_ns()
    proc = subprocess.run(['ps', '-p', str(pid), '-o', 'pid=,lstart=,time=,rss=,pagein=,ucomm='],
                          env=dict(os.environ, LC_ALL='C'), capture_output=True, text=True)
    if proc.returncode == 1 and not proc.stdout.strip():
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return None
    proc.check_returncode()
    fields = proc.stdout.split()
    if len(fields) != 10 or int(fields[0]) != pid or not fields[-1].startswith('qemu-system-'):
        raise ValueError('expected a running QEMU process')
    identity = tuple(fields[:6] + fields[-1:])
    minutes, seconds = fields[6].split(':')
    cpu = int(minutes)*60000 + round(float(seconds)*1000)
    stats = subprocess.check_output(['vm_stat'], text=True, env=dict(os.environ, LC_ALL='C'))
    page = int(re.search(r'page size of (\d+) bytes', stats)[1])
    values = dict(re.findall(r'^([A-Za-z]+):\s+(\d+)\.', stats, re.M))
    vm = [int(values[name]) for name in ('Pageins', 'Pageouts', 'Swapins', 'Swapouts',
                                          'Compressions', 'Decompressions')]
    return identity, (stamp, start, time.monotonic_ns()-start, cpu, int(fields[7]),
                      int(fields[8]), page, *vm)


def record(pid, output):
    first = sample(pid)
    if first is None:
        raise ValueError('QEMU already exited')
    identity, row = first
    with output.open('x', buffering=1) as f:
        print('wall_ns mono_ns cost_ns qemu_cpu_ms qemu_rss_KiB qemu_pageins host_page_B'
              ' host_pageins host_pageouts host_swapins host_swapouts host_compressions'
              ' host_decompressions', file=f)
        while True:
            print(*row, file=f)
            time.sleep(max(0, 4-(time.monotonic_ns()-row[1])/1e9))
            result = sample(pid)
            if result is None:
                return
            current, row = result
            if current != identity:
                raise ValueError('emulator process changed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pid', type=int)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.pid <= 0:
        parser.error('expected a positive PID')
    record(args.pid, args.output)
