"""Use one SS2 suite profile to lay out the Writer, Calc and Draw modules."""
from pathlib import Path
from bisect import bisect_left
from collections import Counter
from contextlib import redirect_stdout
import re
import argparse
import os
import runpy
import subprocess as sp

tools = runpy.run_path(str(Path(__file__).with_name('module-private251.py')))
order = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))
modules = tools['modules']


def select(root, name, scores):
    # Rank ordinary upstream objects by phase-weighted function count.
    # Leave the port-specific replacements and generated sources untouched.
    addresses = sorted((pos, mask.bit_count()) for mask, pos in scores.values())
    starts = [a for a, _ in addresses]
    prefix = '/tmp/check/workdir/CxxObject/'
    ranked = Counter()
    for line in (root/(name+'.layout')).read_text().splitlines():
        row = line.split()
        if len(row) != 4 or row[0] != '.text' or not row[3].startswith(prefix):
            continue
        a, size = (int(v, 16) for v in row[1:3])
        unit = row[3][len(prefix):-2]
        if not Path('/src', unit+'.cxx').is_file():
            continue
        score = sum(n for _, n in addresses[bisect_left(starts, a):bisect_left(starts, a+size)])
        if score:
            ranked[unit] += score
    hot = [u for u, _ in ranked.most_common(100)]
    if not hot:
        raise ValueError(name)
    print(name, len(hot), sum(ranked[u] for u in hot), sum(ranked.values()), flush=True)
    (root/(name+'.hot')).write_text(''.join(u+'\n' for u in hot))


def relink(d, root, name, base, script, objects, args, scores, flags, start):
    if name == 'libsclo.so':
        base, objects = args.formatter.resolve(), args.formatter.resolve()/'objects.list'
    expected = (args.plan/(name+'.sha')).read_text().strip()
    if tools['digest'](base/name) != expected:
        raise ValueError('module input mismatch '+name)
    names = (args.plan/(name+'.names')).read_text().splitlines()
    if not names or not all(re.fullmatch('_Z[A-Za-z0-9_]+', n) for n in names):
        raise ValueError(name)
    version = root/(name+'.map')
    original = (base/script).read_text()
    if original.count('local:') != 1:
        raise ValueError(script)
    version.write_text(original.replace('local:', 'local: '+'; '.join(names)+';'))
    inputs = objects.read_text().split()
    all_changes = dict(line.split() for line in (root/'changes.tsv').read_text().splitlines())
    wanted = (root/(name+'.hot')).read_text().splitlines()
    changes = root/(name+'.tsv')
    replacements = {}
    for unit in wanted:
        old = '/tmp/check/workdir/CxxObject/'+unit+'.o'
        # The profile used the header build. Preserve demand-loaded formatting
        # from the staged Calc build even when the donor ran this unit.
        if unit == 'sc/source/core/tool/interpretercontext':
            if old in inputs or str(base/'interpretercontext.o') not in inputs:
                raise ValueError('unexpected Calc formatter objects')
            continue
        new = all_changes[old]
        if inputs.count(old) != 1 or Path(new) != root/'split'/(unit+'.o'):
            raise ValueError(unit)
        replacements[old] = new
    changes.write_text(''.join(f'{a}\t{b}\n' for a,b in replacements.items()))
    listing = root/(name+'.list')
    listing.write_text(' '.join(replacements.get(x, x) for x in inputs)+'\n')
    fragment = root/(name+'.ld')
    with fragment.open('w') as out, redirect_stdout(out):
        order['make_order'](changes, scores)
    layout = root/(name+'.order')
    layout.write_text('.text : {\n'+fragment.read_text()+'}\n')
    if os.getenv('SST251_DATA_ORDER') == '1':
        data = runpy.run_path(str(Path(__file__).with_name('data-order251.py')))
        with layout.open('a') as out, redirect_stdout(out):
            data['emit'](changes, scores, ())
    d.flags = [*flags, '-Wl,--version-script='+str(version),
               '-Wl,--section-ordering-file='+str(layout)]
    d.start = [*start, base/'hint.o']
    d.liblists[name] = listing
    dest = root/'candidate'
    if d.link(name, dest):
        raise RuntimeError((root/name).read_text()[-1000:])
    stripped = root/'stripped'
    stripped.mkdir(exist_ok=True)
    sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', '-o',
            stripped/name, dest/name], check=True)
    deps, symbols = tools['contract'](base/name)
    for symbol in names:
        symbols[symbol,'FUNC','GLOBAL','DEFAULT',False,''] -= 1
    actual, exports = tools['contract'](stripped/name)
    if actual != deps or symbols != exports:
        raise ValueError((name, deps == actual, (symbols-exports).most_common(5),
                          (exports-symbols).most_common(5)))
    print(name, len(replacements), 'split objects', len(fragment.read_text().splitlines()),
          'section requests', (stripped/name).stat().st_size, 'bytes', flush=True)


def main():
    parser = argparse.ArgumentParser()
    for name in ['profiles', 'formatter', 'plan', 'build']:
        parser.add_argument(name, type=Path)
    parser.add_argument('--link', action='store_true')
    args = parser.parse_args()
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as d
    root = args.build.resolve()
    root.mkdir(exist_ok=True)
    d.logs = root
    flags, start = d.flags, d.start
    recipes = [(d.root/'info', 'writer.map', d.m/'info251.list'),
               (d.root/'header', 'calc.map', d.m/'header251.list'),
               (d.root/'preview-demand', 'preview.map', d.m/'preview-demand251.list')]
    tags = {int(bit): tag for bit, tag in (line.split() for line in
            (args.profiles/'tags52').read_text().splitlines())}
    if sorted(tags) != list(range(1, 32)):
        raise ValueError('incomplete phase list')
    for name, (base, script, objects), app in zip(modules, recipes, ('writer', 'calc', 'draw')):
        d.start = [*start, base/'hint.o']
        d.liblists[name] = objects
        dest = root/'reference'
        d.flags = [*flags, '-Wl,--version-script='+str(base/script),
                   '-Wl,-Map='+str(root/(name+'.layout'))]
        if d.link(name, dest):
            raise RuntimeError((root/name).read_text()[-1000:])
        stripped = root/(name+'.stripped')
        sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', '-o', stripped, dest/name],
               check=True)
        if tools['digest'](stripped) != tools['digest'](base/name):
            raise ValueError('donor relink differs '+name)
        # Ignore coincident instruction bytes at reused addresses in another app.
        mask = sum(1 << bit for bit, tag in tags.items() if tag.startswith(app+'-'))
        matched = root/(name+'.matched')
        with (args.profiles/(name+'.tsv')).open() as src, matched.open('w') as out:
            out.write(next(src))
            out.write(next(src))
            for row in src:
                prefix, bits = row.rsplit(None, 1)
                active = int(bits, 16) & mask
                if active:
                    print(prefix, hex(active), file=out)
        scores = order['weights'](dest/name, matched)
        if args.link:
            relink(d, root, name, base, script, objects, args, scores, flags, start)
        else:
            select(root, name, scores)
        print(name, len(scores), 'unique traced functions', flush=True)


if __name__ == '__main__':
    main()
