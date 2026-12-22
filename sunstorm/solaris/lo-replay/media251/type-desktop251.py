# SPDX-License-Identifier: MPL-2.0
"""Recompile the desktop units contributing duplicated local bootstrap type bodies."""
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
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
        # Scalar replacement may specialize the very same inline definition
        # to different lengths in different translation units. Match the
        # overload by name to select compiler inputs only. Keep individual
        # extents for the link map. Never merge objects by symbol spelling.
        if binding == 0 and '.isra.' in name and name.startswith((
                '_ZN3com3sun4star', '_ZNK3com3sun4star', '_ZN4cppu',
                '_ZN3rtl14StaticWithInit', '_ZN10comphelper26OInterfaceContainerHelper4')):
            groups[name].append((start, length))
    result = defaultdict(list)
    for name, variants in groups.items():
        if len(variants) > 1:
            for start, length in variants:
                result[name, length].append(start)
    return dict(result)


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
    # Native and dedicated data objects have different header and
    # compiler contracts. Retain their reviewed recipes.
    dedicated = {line.split()[0] for line in (here/'desktop-overlay251.list').read_text().splitlines()
                if line.split()[3].split('+')[0] in ('native','data','nss')}
    names = sorted(objects - dedicated)
    signature = sha256(''.join(n+'\n' for n in names).encode()).hexdigest()
    print(len({key for key, _ in groups}), 'names in', len(names), 'objects', signature)
    if signature != 'df10fa94ff62a79fe9e736cfa66e738db849fdbfb774ac03985b1808962c8226':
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


def shared_headers(src, dest):
    # Restrict clone suppression to the LO methods observed in these links.
    # Turning off IPA-SRA on a whole source file also changes which libstdc++
    # weak definitions are emitted. Keep installed SDK headers untouched.
    uno = 'com/sun/star/uno/'
    for path, signatures in (
        (uno+'Sequence.hxx', ('inline ::com::sun::star::uno::Type const &\ngetTypeFavourUnsigned(',)),
        (uno+'Reference.hxx', ('inline bool BaseReference::operator == ( XInterface * pInterface )',
                               'inline bool BaseReference::operator < (')),
        ('comphelper/interfacecontainer4.hxx', ('sal_Int32 OInterfaceContainerHelper4<ListenerT>::removeInterface(',)),
        ('rtl/instance.hxx', ('    static T & get() {',)),
    ):
        text = (src/path).read_text()
        first = 0
        count = 1
        if path == 'rtl/instance.hxx':
            first = text.index('class StaticWithInit {')
            count = 2
        body = text[first:]
        for signature in signatures:
            if body.count(signature) != count:
                raise ValueError(('review shared SPARC inline method', path, signature))
            body = body.replace(signature, '[[gnu::noclone]] ' + signature)
        out = dest/path
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('x') as header:
            header.write(text[:first]+body)


def command(table, src, build, sources, unit, target, overlay):
    generated = sources/'sources' if sources else None
    changed = sources/'changed' if sources else None
    args = desktop['gbuild_unit'](table, src, generated, changed, unit, target)
    if 'split' in unit[2].split('+'):
        args.append('-ffunction-sections')
    if overlay:
        private = '-I'+str(src/'include')
        if args.count(private) != 1:
            raise ValueError(('review private header order', unit))
        args.insert(args.index(private), '-I'+str(overlay.parent/'inline'))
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
    shared_headers(src/'include', out/'inline')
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


def check_sources(src, sources):
    # The original narrow contributor set never compiled compbase.cxx or
    # used the configuration cache header. Detect stale partial trees before
    # submitting hundreds of compilations. Keep the object checks as well.
    changed = sources/'changed'
    with TemporaryDirectory() as directory:
        expected = Path(directory)
        desktop['changed_sources'](src, expected)
        metadata = Path('DocumentMetadataAccess.cxx')
        subprocess.run([sys.executable, here/'rdf-demand251.py',
                        src/'sfx2/source/doc'/metadata, expected/metadata], check=True)
        for rel in desktop['files'](expected):
            candidate = (sources/'sources' if rel == metadata else changed)/rel
            if (candidate.is_symlink() or not candidate.is_file()
                    or candidate.read_bytes() != (expected/rel).read_bytes()):
                raise ValueError(('stale desktop source', rel))


def rebuild(src, build, sources, profile, link, out, jobs):
    check_sources(src, sources)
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
