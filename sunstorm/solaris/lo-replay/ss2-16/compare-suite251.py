"""Compare complete SS2 qualification batches. Report every changed frame for review."""
import argparse
from hashlib import sha256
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


# Settled GX captures from batch 173. Sample the edited content away
# from the blinking caret. Calc's second probe checks the scrolled row labels.
probes = {
    'writer': (
        ((254, 240, 340, 265), '13de2a367fb6540f8fcc85d9a88f34c5ebfddf809e82c19a99255058dcf8c8a3'),
        ((254, 656, 328, 678), 'c13c1f1517b6f5af0e07a0cbb6e4fdbdadb844a28cd04812519ee4203638f43a')),
    'calc': (
        ((100, 174, 120, 202), 'e3019623d7c4a75a5b431d66585618801f14b77bec8faae304d83abb631cb59c'),
        ((10, 173, 39, 220), '6e615237f5a0a284957f322e400891a72954d9213e52903c1f2055f959873ab2')),
    'draw': (
        ((445, 236, 744, 290), '308da192e3761798e518f5bfef36397ab142e6a60bfc4d23d99d33d64cf4fb2f'),
        ((445, 260, 744, 314), '9a09d752fd8d0d9b0d7a3e3904bc4a1dd379da90ac4d13b311bf851b866fca74')),
}


def writer_navigation(vm):
    # Compare within one session so palette changes do not affect the test.
    # The left paper margin includes the page boundary but excludes text,
    # caret, mouse pointer and spelling decorations. Reopen moves the window.
    positions = {}
    for phase in ('edit', 'second', 'home', 'down', 'back', 'save'):
        with Image.open(vm/'warm-writer'/f'writer-{phase}.png') as image:
            positions[phase] = tuple(image.crop(box).convert('RGB').tobytes() for box in
                                     ((190, 154, 210, 650), (1120, 145, 1134, 626)))
    failures = []
    for i, part in enumerate(('page margin', 'scrollbar')):
        # Inserting a page changes thumb length. Compare the thumb only
        # after insertion, while the page count stays constant.
        top = 'home' if part == 'scrollbar' else 'edit'
        if positions[top][i] == positions['second'][i]:
            failures.append(('writer', part, 'no initial movement'))
        for phase in ('home', 'down', 'back', 'save'):
            expected = 'second' if phase == 'down' else top
            if positions[phase][i] != positions[expected][i]:
                failures.append((f'writer-{phase}.png', part, 'expected '+expected))
    return failures


def check_render(vm):
    failures = writer_navigation(vm)
    for app, (folder, _, _) in apps.items():
        phases = ['home', 'down', 'back', 'save', 'reopen']
        if app == 'writer':
            phases.extend(['second', 'end'])
        for phase in phases:
            box, expected = probes[app][phase in ('down', 'second', 'end')]
            # CDE places the reopened window five pixels right and 23 up.
            if phase in ('reopen', 'end'):
                a, b, c, d = box
                box = a+5, b-23, c+5, d-23
            path = vm/folder/f'{app}-{phase}.png'
            with Image.open(path) as im:
                if im.size != (1152, 900):
                    raise ValueError((path, im.size))
                actual = sha256(im.crop(box).convert('RGB').tobytes()).hexdigest()
            if actual != expected:
                failures.append((path.name, box, actual))
    if failures:
        raise ValueError(('render probe mismatches', failures))
    print(vm.name, 'all 17 content probes matched batch 173')


def counters(vm, *, curve_ram=16):
    settings = dict(line.split('=', 1) for line in (vm/'test-mode.txt').read_text().splitlines())
    roles = {16: 'qualification', 32: 'memory-development',
             48: 'memory-development', 64: 'ui-development'}
    if (settings['role'], settings['ram_MiB'], settings['disk_bytes_per_second']) != (
            roles[curve_ram], str(curve_ram), '4194304'):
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


def check_metadata(archive):
    # Writer and Calc fixtures serialize a minimal ODF package graph.
    # Compare required statements independently of XML prefixes and order.
    m = '{urn:oasis:names:tc:opendocument:xmlns:manifest:1.0}'
    package = ET.fromstring(archive.read('META-INF/manifest.xml'))
    types = [entry.get(m+'media-type') for entry in package.findall(m+'file-entry')
             if entry.get(m+'full-path') == 'manifest.rdf']
    if types != ['application/rdf+xml'] or archive.namelist().count('manifest.rdf') != 1:
        raise ValueError((archive.filename, 'invalid RDF package entry', types))
    rdf = '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'
    meta = 'http://docs.oasis-open.org/ns/office/1.2/meta/'
    graph = ET.fromstring(archive.read('manifest.rdf'))
    required = {('', rdf+'type', meta+'pkg#Document'),
                ('', '{'+meta+'pkg#}hasPart', 'content.xml'),
                ('content.xml', rdf+'type', meta+'odf#ContentFile')}
    if graph.tag != rdf+'RDF':
        raise ValueError((archive.filename, graph.tag))
    for node in graph.findall(rdf+'Description'):
        for prop in node:
            required.discard((node.get(rdf+'about'), prop.tag, prop.get(rdf+'resource')))
    if required:
        raise ValueError((archive.filename, 'missing RDF statements', required))


def saved(path):
    verify(path.read_bytes(), path.suffix)
    with ZipFile(path) as archive:
        if path.suffix in ('.ods', '.odt'):
            check_metadata(archive)
        if path.suffix == '.ods':
            return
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
    parser.add_argument('--check-render', action='store_true',
                        help='require exact settled content probes on the candidate')
    args = parser.parse_args()
    compare(args.reference, args.candidate)
    if args.check_render:
        check_render(args.candidate)
