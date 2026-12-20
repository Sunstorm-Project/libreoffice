"""Compare ABI-preserving name placement on final staged SPARC images."""
import itertools
from pathlib import Path
import runpy
import sys

model = runpy.run_path(str(Path(__file__).with_name('lookup-reuse251.py')))
core, apps = model['core'], model['apps']
sections = ('.rela.dyn', '.rela.plt')


def reordered(images, interleave):
    seen = {name: {} for name in images}

    def track(name, image, index):
        seen[name].setdefault(index, len(seen[name]))
        yield from model['symbol_pages'](name, image, index)

    streams = [model['pages'](images, app, sections, (core, app), track) for app in apps]
    sequence = itertools.zip_longest(*streams) if interleave else itertools.chain(*streams)
    for _ in sequence:
        pass
    result = {}
    for name, image in images.items():
        # Keep unvisited strings in their previous relative order.
        result[name] = image.pack({
            i: -seen[name].get(i, len(image.sy) + symbol[0])
            for i, symbol in enumerate(image.sy)})
    return result


def study(program):
    images = {n: model['ops']['read_image'](program, n) for n in (core, *apps)}
    serial = reordered(images, False)
    parallel = reordered(images, True)
    print('layout module', *model['caps'])
    for label, group in [('current', images), ('serial', serial),
                         ('interleaved', parallel), ('modules', {**serial, core: images[core]})]:
        for app in apps:
            stream = list(model['pages'](group, app, sections, (core, app)))
            print(label, app, *(model['misses'](stream, c) for c in model['caps']))


if __name__ == '__main__':
    study(Path(sys.argv[1]))
