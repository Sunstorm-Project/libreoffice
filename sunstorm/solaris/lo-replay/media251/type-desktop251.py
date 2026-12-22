# SPDX-License-Identifier: MPL-2.0
"""Recompile the desktop units contributing duplicated local bootstrap type bodies."""
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
desktop = runpy.run_path(str(here/'desktop-objects251.py'))
blocks = runpy.run_path(str(here/'block-order251.py'))


def duplicates(binary, symbols):
    image, headers, names = blocks['sections'](binary)
    addr, offset, size = headers[names.index('.text')][3:6]
    digest = sha256(image[offset:offset+size]).hexdigest()
    expected = ['text_sha256', digest, str(offset), str(size)]
    aliases = defaultdict(set)
    for name, pos, length, binding in blocks['functions'](symbols, expected, binding=True):
        aliases[addr+pos-offset, length].add((name, binding))
    groups = defaultdict(list)
    end = addr
    for (start, length), entries in sorted(aliases.items()):
        if start < end:
            raise ValueError('overlapping text symbols')
        end = start+length
        if len(entries) != 1:
            continue
        (name, binding), = entries
        if (binding == 0 and '.isra.' in name
                and name.startswith(('_ZN3com3sun4star', '_ZNK3com3sun4star'))
                and any(part in name for part in ('cppu_detail_getUnoType', 'TypeclEv', 'static_typeEPv'))):
            groups[name, length].append(start)
    return {key: spans for key, spans in groups.items() if len(spans) > 1}


def contributors(link):
    groups = duplicates(link/'soffice.bin', link/'exec')
    _, spans = runpy.run_path(str(here/'class-map251.py'))['rows'](link)
    starts = [row[0] for row in spans]
    objects = set()
    for (_, size), addresses in groups.items():
        for pos in addresses:
            start, length, name, _ = spans[bisect_right(starts, pos)-1]
            if not start <= pos < pos+size <= start+length or name.count('/objects/') != 1:
                raise ValueError(('unknown type owner', name, pos))
            objects.add('objects/'+name.split('/objects/')[1])
    names = sorted(objects)
    signature = sha256(''.join(n+'\n' for n in names).encode()).hexdigest()
    print(len(groups), 'groups in', len(names), 'objects', signature)
    if signature != 'dd3eda2aab0eaa6363c4ea861d172768839f54913111ee16473933eccfd60802':
        raise ValueError('review bootstrap type contributors')
    return names


def units(profile, names):
    work, custom = desktop['inventory'](profile)
    result = {}
    for name in names:
        if name in custom:
            result[name] = custom[name]
        else:
            stem = work[name].relative_to('CxxObject').with_suffix('')
            result[name] = (str(stem), None, 'stock')
    return result


def command(table, src, build, sources, unit, target, overlay):
    generated = sources/'sources' if sources else None
    changed = sources/'changed' if sources else None
    args = desktop['gbuild_unit'](table, src, generated, changed, unit, target)
    if 'split' in unit[2].split('+'):
        args.append('-ffunction-sections')
    if overlay:
        normal = '-I'+str(build/'workdir/UnoApiHeadersTarget/udkapi/normal')
        if args.count(normal) != 1:
            raise ValueError(('review header order', unit))
        args.insert(args.index(normal), '-I'+str(overlay))
    return args


def compile_pairs(src, build, sources, plan, originals, out, jobs, libraries=None):
    out.mkdir()
    overlay = out/'normal'
    runpy.run_path(str(here/'type-accessors251.py'))['overlay'](
        build/'workdir/UnoApiHeadersTarget/udkapi/normal', overlay)
    table = desktop['recipes']({unit[0] for unit in plan.values()}, src, build, out/'commands',
                               libraries or desktop['libraries'])

    def compile_pair(name):
        for mode in ('control', 'trial'):
            target = out/mode/name
            target.parent.mkdir(parents=True, exist_ok=True)
            args = command(table, src, build, sources, plan[name], target,
                           overlay if mode == 'trial' else None)
            with target.with_suffix('.log').open('x') as log:
                subprocess.run(args, cwd=src, stdout=log, stderr=subprocess.STDOUT, check=True)
            if mode == 'control' and target.read_bytes() != originals[name].read_bytes():
                raise ValueError(('different control object', name))

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(compile_pair, plan))


def rebuild(src, build, sources, profile, link, out, jobs):
    plan = units(profile, contributors(link))
    originals = {name: profile/name for name in plan}
    compile_pairs(src, build, sources, plan, originals, out, jobs)
    shutil.copytree(profile, out/'profile')
    for name in plan:
        shutil.copyfile(out/'trial'/name, out/'profile'/name)
    print(len(plan), 'matched control objects and replacement objects')


if __name__ == '__main__':
    if len(sys.argv) != 8:
        raise SystemExit('SRC BUILD DESKTOP_SOURCES PROFILE LINK_TRIAL OUT JOBS')
    rebuild(*(Path(p).resolve() for p in sys.argv[1:7]), int(sys.argv[7]))
