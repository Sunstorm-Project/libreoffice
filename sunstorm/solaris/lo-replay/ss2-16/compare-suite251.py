"""Compare complete SS2 qualification batches. Report every changed frame for review."""
import argparse
import runpy
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageChops

verify = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                            'media251/verify-saved.py'))['verify']
apps = {
    'calc': ('results', '.ods', 'open first formula home down back save reopen'),
    'writer': ('warm-writer', '.odt', 'open edit break second home down back save reopen end'),
    'draw': ('warm-draw', '.odg', 'open select home down back save reopen'),
}


def counters(vm):
    settings = dict(line.split('=', 1) for line in (vm/'test-mode.txt').read_text().splitlines())
    if (settings['role'], settings['ram_MiB'], settings['disk_bytes_per_second']) != (
            'qualification', '16', '4194304'):
        raise ValueError(settings)
    expected = []
    for app, (_, _, phases) in apps.items():
        steps = phases.replace('reopen', 'open-exit reopen-start reopen')
        expected.extend(app+'-'+step for step in ('open-start '+steps+' reopen-exit').split())
    result = {}
    prior = None
    for line in (vm/'symbol-io.tsv').read_text().splitlines():
        tag, _, read, written, ops, writes, *_ = line.split()
        current = tuple(map(int, (read, written, ops, writes)))
        if prior and any(a < b for a, b in zip(current, result[prior])):
            raise ValueError(line)
        if tag != prior and tag in result:
            raise ValueError(tag)
        result[tag] = current
        prior = tag
    if list(result) != expected:
        raise ValueError((vm, list(result)))
    return result


def saved(path):
    verify(path.read_bytes(), path.suffix)
    if path.suffix == '.ods':
        return
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read('content.xml'))
    if path.suffix == '.odg':
        pages = root.findall('.//{*}drawing/{*}page')
        texts = [[''.join(p.itertext()) for p in page.findall('.//{*}text-box//{*}p')]
                 for page in pages]
        expected = [['Sunstorm SS2']]+[[f'Sunstorm page {i}'] for i in range(2, 25)]
    else:
        texts = [''.join(p.itertext()) for p in root.findall('.//{*}text//{*}p')]
        expected = ['Sunstorm SS2', 'Second page']
    if texts != expected:
        raise ValueError((path, texts))


def samples(path):
    lines = path.read_text().splitlines()
    if lines[0].split() != 'epoch rssKiB virtKiB brkKiB userMs sysMs minor major'.split():
        raise ValueError(path)
    rows = [list(map(int, line.split())) for line in lines[1:]]
    if not rows or any(len(row) != 8 or min(row) < 0 for row in rows):
        raise ValueError(path)
    for a, b in zip(rows, rows[1:]):
        if any(a[i] > b[i] for i in (0, 6, 7)) or sum(a[4:6]) > sum(b[4:6]):
            raise ValueError((path, a, b))
        if a[4] > b[4] or a[5] > b[5]:
            print('CPU split decreased', path.name, b[0], b[4]-a[4], b[5]-a[5])
    return max(row[1] for row in rows), sum(rows[-1][4:6]), rows[-1][-1]


def compare(reference, candidate):
    runs = [(vm, counters(vm)) for vm in (reference, candidate)]
    for app, (folder, ext, phases) in apps.items():
        for vm, io in runs:
            root = vm/folder
            saved(root/(app+ext))
            data = [samples(root/f'{app}-{mode}.txt') for mode in ('open', 'reopen')]
            peak, cpu, faults = zip(*data)
            delta = [b-a for a, b in zip(io[app+'-open-start'], io[app+'-reopen-exit'])]
            print(app, vm.name, 'read/write MiB', *(round(n/1048576, 2) for n in delta[:2]),
                  'peak KiB', max(peak), 'CPU s', sum(cpu)/1000, 'major', sum(faults))
        identical = 0
        for phase in phases.split():
            name = f'{app}-{phase}.png'
            frames = []
            for vm, _ in runs:
                with Image.open(vm/folder/name) as im:
                    if im.size != (1152, 900):
                        raise ValueError((vm, name, im.size))
                    frames.append(im.convert('RGB'))
            rect = ImageChops.difference(*frames).getbbox()
            if rect:
                print('review', name, rect)
            else:
                identical += 1
        print(app, identical, 'of', len(phases.split()), 'frames identical')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    compare(args.reference, args.candidate)
