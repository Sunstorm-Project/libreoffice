"""Compare four marked SS2 runs against a single verified, stopped UFS image."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
cost = runpy.run_path(str(here/'compare-cost251.py'))
suite = cost['suite']
lookup = {'.dynsym', '.dynstr', '.hash', '.gnu.version', '.gnu.version_r'}
prefix = '/export/home/lo37/libreoffice/'
mib = 1024**2


def digest(path):
    h = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(mib), b''):
            h.update(block)
    return h.hexdigest()


def verify_run(vm, ram, hashes, disk, *, maximized=False):
    cost['require_uninstrumented'](vm)
    receipt = (vm/'provenance305.txt').read_text().splitlines()
    if [line.split('  ', 1)[0] for line in receipt] != hashes:
        raise ValueError((vm, 'different package, extent map or backing image'))
    info = json.loads((vm/'disk305.json').read_text())
    if (info['format'] != 'qcow2' or Path(info['full-backing-filename']).resolve() != disk
            or Path(info['filename']).resolve() != (vm/'root.qcow2').resolve()):
        raise ValueError((vm, 'unexpected disk'))
    evidence = (vm/'results/calc-depth.txt').read_text()
    if (not re.search(rf'(?im)^Memory size: +{ram} +Megabytes\b', evidence)
            or not re.search(r'depth of root window: +8 planes\b', evidence)):
        raise ValueError((vm, 'unexpected guest memory or depth'))
    suite['check_render'](vm, maximized=maximized)
    for app, (folder, ext, _) in suite['apps'].items():
        suite['saved'](vm/folder/(app+ext))


def sections(rows):
    read, repeated = Counter(), Counter()
    for row in csv.DictReader(rows, delimiter='\t'):
        if not row['path'].startswith(prefix) or row['end'].split('-')[-1] not in ('open', 'reopen'):
            continue
        section = row['category']
        key = 'lookup' if section in lookup else {'.text':'code', '.rodata':'rodata'}.get(section, 'other')
        read[key] += int(row['read_bytes'])
        repeated[key] += int(row['reread_bytes'])
    return read, repeated


def measure(vm, ram, blockmap, tree):
    run = cost['measure'](vm, blockmap, curve_ram=ram)
    groups = cost['breakdown'](run)
    groups['total'] = cost['combine'](list(run.values()))
    for app in suite['apps']:
        groups[app] = cost['combine']([row for tag, row in run.items() if tag.startswith(app+'-')])
    # Separate cold and return visits. The suite-wide sum can obscure a
    # regression in one editor when the next reuses its resident mappings.
    for app in suite['apps']:
        for mode in ('open','reopen'):
            tag = app+'-'+mode
            groups[tag] = run[tag]
    env = dict(os.environ, SST251_UFS_PREFIX='/export/home/lo37/', SST251_BY_SECTION='1',
               SST251_CUMULATIVE='0', SST251_OPEN_ONLY='0', SST251_SCROLL_PAGES='0')
    raw = subprocess.check_output([sys.executable, here/'read-reuse251.py', vm, blockmap, tree],
                                  env=env, text=True)
    read, repeated = sections(raw.splitlines())
    startup = groups['startup'][0]
    if not read or sum(read.values()) != sum(n for k,n in startup.items() if k.startswith(prefix)):
        raise ValueError((vm, 'launch section totals disagree'))
    return groups, read, repeated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('package', 'map', 'disk', 'vm16', 'vm32', 'vm48', 'vm64'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--maximized', action='store_true',
                        help='require maximized editor frames and use the corresponding content probes')
    args = parser.parse_args()
    hashes = [digest(p) for p in (args.package/'SHA256SUMS', args.map, args.disk)]
    subprocess.run([sys.executable, here/'package-ufs251.py', args.package,
                    '--installed', args.disk], check=True)
    runs = [args.vm16,args.vm32,args.vm48,args.vm64]
    print('launch policy',*suite['policy']['compare'](runs,suite['apps']))
    results = {}
    for ram in (16,32,48,64):
        vm = getattr(args, 'vm'+str(ram))
        verify_run(vm, ram, hashes, args.disk.resolve(), maximized=args.maximized)
        results[ram] = measure(vm, ram, args.map, args.package/'tree')
    print('manifest', hashes[0])
    print('ram_MiB group guest_read_MiB swap_read_MiB guest_write_MiB cpu_s major peak_rss_KiB peak_brk_KiB')
    for ram, (groups, _, _) in results.items():
        for group, values in groups.items():
            fields = cost['metrics'](values)
            print(ram, group, *(f'{n:.3f}' for n in fields[:4]), *fields[4:])
    print('ram_MiB launch_section read_MiB reread_MiB')
    for ram, (_, read, repeated) in results.items():
        read['all'], repeated['all'] = sum(read.values()), sum(repeated.values())
        for key in ('code','lookup','rodata','other','all'):
            print(ram, key, f'{read[key]/mib:.3f}', f'{repeated[key]/mib:.3f}')


if __name__ == '__main__':
    main()
