# SPDX-License-Identifier: MPL-2.0
"""Reconstruct the profiled desktop from its configured gbuild tree and source overlays."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
import os
import re
import runpy
import shlex
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
compiler = 'sparc-sun-solaris2.7-g++'
libraries = ('fwk tk sfx sofficeapp tl comphelper utl ucbhelper svl vcl sb canvastools '
             'docmodel i18nutil lng sax sot xmlscript basegfx drawinglayer drawinglayercore '
             'editeng svt svx svxcore xo').split()
stock = {'CObject', 'CxxObject', 'GenCxxObject', 'UnpackedTarball', 'LinkTarget'}


def files(folder):
    for f in sorted(folder.rglob('*')):
        if f.is_symlink():
            raise ValueError('indirect input '+str(f))
        if f.is_file():
            yield f.relative_to(folder)


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def inventory(root):
    overlays = {}
    for line in (here/'desktop-overlay251.list').read_text().splitlines():
        name, stem, source, options = line.split()
        if (name in overlays or not re.fullmatch(r'[\w/-]+', stem)
                or not re.fullmatch(r'[\w/-]+\.cxx', source) or Path(source).is_absolute()
                or not re.fullmatch(r'(gbuild|speed|native|data|nss)(\+headers)?(\+split)?', options)):
            raise ValueError(line)
        overlays[name] = (stem, source, options)
    speed = set((here/'desktop-o2251.list').read_text().splitlines())
    regular = {}
    work = {}
    body = (root/'body').read_text().splitlines()
    objects = [name for name in body if name.startswith('objects/') and name.endswith('.o')]
    if len(objects) != len(set(objects)):
        raise ValueError('duplicate desktop object')
    for name in body:
        if not name.startswith('objects/'):
            continue
        if not re.fullmatch(r'objects/[\w.+/-]+', name) or '..' in Path(name).parts:
            raise ValueError(name)
        path = Path(name)
        if name == 'objects/CxxObject/framework/source/uielement/toolbarmanager.o':
            # Preserve the original compiler options and profile object path.
            regular[name] = ('framework/source/uielement/toolbarmanager', None, 'speed')
        elif path.parts[1] in stock:
            work[name] = path.relative_to('objects')
        elif path.suffix == '.o' and name not in overlays:
            stem = str(path.relative_to('objects').with_suffix(''))
            if path.parts[1] == 'overlay':
                raise ValueError('unknown or duplicate object '+name)
            opts = 'speed' if stem in speed else 'gbuild'
            regular[name] = (stem, None, opts+'+split')
    if not speed <= {s for s, _, _ in regular.values()}:
        raise ValueError('review optimized units')
    if not overlays.keys() <= set(body):
        raise ValueError('review desktop overlay list')
    work['main.o'] = Path('CObject/desktop/source/app/main.o')
    return work, {**overlays, **regular}


def capture(profile, build, generated, dest):
    work, custom = inventory(profile)
    expected = {Path(name) for _, name, _ in custom.values()
                if name and not name.startswith(('language/', 'config/'))}
    sources = list(files(generated))
    found = {p for p in sources if p.suffix == '.cxx'}
    if expected != found:
        raise ValueError(('missing or stale overlay sources', sorted(expected ^ found)))
    dest.mkdir()
    for p in sources:
        if p.parts[0] in ('config', 'language') or p.suffix not in ('.cxx', '.hxx', '.h', '.inc'):
            raise ValueError('unexpected source input '+str(p))
        copy(generated/p, dest/'sources'/p)
    with (dest/'profile.sha256').open('x') as manifest:
        for p in files(profile):
            value = digest(profile/p)
            if str(p) in work:
                if digest(build/'workdir'/work[str(p)]) != value:
                    raise ValueError('configured build differs: '+str(p))
            elif str(p) not in custom:
                if p.suffix == '.o':
                    raise ValueError('unclassified object '+str(p))
                copy(profile/p, dest/'fixed'/p)
            print(value, p, file=manifest)
    print(len(work), 'configured inputs,', len(custom), 'objects to compile')


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def recipes(stems, src, build, log, targets=libraries):
    args = ['make', '-f', src/'Makefile.gbuild', '-j3', 'nodep=1', '-n', 'verbose=t']
    for stem in sorted(stems):
        source = src/(stem+'.cxx')
        if not source.is_file():
            raise FileNotFoundError(source)
        args.extend(['-W', source])
    wd = build/'workdir'
    for header in sorted((wd/'Headers/Library').iterdir()):
        args.extend(['-o', header])
    for project in sorted({p.name for d in (wd/'ExternalProject', src/'external') for p in d.iterdir()}):
        args.extend(['-o', wd/'ExternalProject'/project/'build'])
    args.extend('Library_'+name for name in targets)
    with log.open('x') as stream:
        subprocess.run(args, cwd=build, env=dict(os.environ, BUILDDIR=str(build)),
                       stdout=stream, check=True)
    return commands(log, stems, src, build)


def commands(log, stems, src, build):
    paths = {'$S/':src, '$B/':build, '$I/':build/'instdir', '$W/':build/'workdir'}
    result = {}
    for line in log.read_text().splitlines():
        match = re.search(r' -c \$S/(\S+)\.cxx ', line)
        if not match or match[1] not in stems:
            continue
        stem = match[1]
        line = line[line.index(compiler+' '):]
        for key, path in paths.items():
            line = line.replace(key, str(path)+'/')
        args = shlex.split(line)
        source = str(src/(stem+'.cxx'))
        obj = str(build/'workdir/CxxObject'/(stem+'.o'))
        if (stem in result or args[0] != compiler or args.count('-o') != 1
                or args[args.index('-o')+1] != obj or args[args.index('-c')+1] != source
                or not {'-mcpu=v7','-fPIC','-O2'} <= set(args)
                or any(a.startswith('-M') for a in args) or '&&' in args or '$' in line):
            raise ValueError(('unexpected gbuild recipe', stem))
        result[stem] = args
    if stems != result.keys():
        raise ValueError(('missing commands', sorted(stems-result.keys())))
    return result


def native_flags(src, build, unit=''):
    env = dict(os.environ, ui_source_dir=str(src), ui_build_dir=str(build), ui_recipe_dir=str(here))
    command = 'source "$1/ui-flags251.sh"; '
    if unit:
        command += 'ui_flags_for "$2"; printf "%s\\0" "${ui_flags[@]}"'
    else:
        command += 'printf "%s\\0" "${flags[@]}"'
    flags = subprocess.check_output(['bash', '-ec', command, '_', here, unit], env=env)
    return flags.decode().split('\0')[:-1]


def native(group, flags, src, build, stem, unit, recipe):
    if group == 'native':
        return [compiler, *native_flags(src, build, unit.stem.removesuffix('251'))]
    args = [compiler, *flags]
    if unit.stem != 'embeddedfontsmanager':
        args.remove('-DVCL_DLLIMPLEMENTATION')
        args.remove('-DVCL_INTERNALS')
    if group == 'data':
        args.append('-fdata-sections')
        args.extend(f for f in recipe if f.startswith('-I') or
                    (f.startswith('-D') and 'DLLIMPLEMENTATION' in f))
        args.append('-I'+str((src/stem).parent))
    elif group == 'nss':
        args.append('-DSVL_DLLIMPLEMENTATION' if unit.stem == 'dispatch'
                    else '-DCOMPHELPER_DLLIMPLEMENTATION')
        tar = build/'workdir/UnpackedTarball'
        args.extend('-I'+str(tar/d) for d in ('nss/dist/public/nss', 'nss/dist/out/include',
                                             'curl/include'))
    return args


def gbuild_unit(table, src, generated, changed, unit, target):
    stem, file, options = unit
    group, *modes = options.split('+')
    if group not in ('gbuild', 'speed', 'stock'):
        raise ValueError(options)
    args = table[stem].copy()
    args[args.index('-o')+1] = str(target)
    if group == 'stock':
        return args
    source = src/(stem+'.cxx')
    if file:
        args[args.index('-c')+1] = str(generated/file)
        args[1:1] = ['-I'+str(generated), '-I'+str(source.parent)]
    elif changed is not None and (changed/(stem+'.cxx')).is_file():
        args[args.index('-c')+1] = str(changed/(stem+'.cxx'))
        args.extend(['-iquote', str(source.parent)])
        if stem == 'vcl/source/helper/commandinfoprovider':
            args.extend(['-iquote', str(generated)])
    if file == 'menubarwrapper.cxx':
        args[1:1] = ['-I'+str(generated), '-I'+str(here)]
    if group == 'gbuild':
        args.append('-Os')
    if 'headers' in modes:
        root = generated/'config' if file.startswith('config/') else generated
        args.insert(1, '-I'+str(root/'include'))
    return args


def check_changed(rewritten, units):
    expected = {'xmloff/source/draw/shapeimport', 'xmloff/source/style/xmlstyle', 'sfx2/source/bastyp/fltfnc', 'sfx2/source/doc/guisaveas',
                'i18nutil/source/utility/scriptchangescanner', 'desktop/source/app/app', 'svtools/source/config/apearcfg',
                'svtools/source/config/fontsubstconfig', 'comphelper/source/misc/solarmutex',
                'comphelper/source/misc/compbase', 'comphelper/source/misc/configuration',
                'framework/source/layoutmanager/helpers', 'framework/source/helper/statusindicatorfactory',
                'framework/source/uielement/toolbarmanager',
                'framework/source/loadenv/loadenv', 'framework/source/services/pathsettings',
                'framework/source/fwe/classes/addonsoptions', 'sot/source/base/exchange',
                'framework/source/services/substitutepathvars', 'sfx2/source/doc/SfxDocumentMetaData',
                'sfx2/source/appl/appuno',
                'framework/source/services/modulemanager',
                'framework/source/fwe/helper/titlehelper', 'framework/source/services/autorecovery',
                'editeng/source/editeng/editdoc',
                'editeng/source/editeng/impedit5',
                'editeng/source/editeng/ContentNode',
                'framework/source/helper/titlebarupdate',
                'framework/source/uiconfiguration/windowstateconfiguration',
                'framework/source/uiconfiguration/moduleuicfgsupplier',
                'framework/source/uiconfiguration/moduleuiconfigurationmanager',
                'framework/source/uiconfiguration/uiconfigurationmanager',
                'framework/source/accelerators/presethandler',
                'framework/source/jobs/jobexecutor',
                'unotools/source/config/eventcfg',
                'sfx2/source/notify/globalevents',
                'sfx2/source/notify/eventsupplier',
                'sfx2/source/view/frmload',
                'sfx2/source/view/sfxbasecontroller',
                'editeng/source/editeng/eerdll', 'editeng/source/items/textitem',
                'svx/source/form/fmview', 'toolkit/source/helper/property',
                'sfx2/source/control/msgpool', 'sfx2/source/control/objface',
                'svl/source/items/itemprop', 'svl/source/items/itemset',
                'svl/source/items/itempool', 'svx/source/stbctrls/selctrl',
                'svx/source/svdraw/svdattr',
                'svx/source/svdraw/svdmodel', 'svx/source/unodraw/unoshtxt',
                'unotools/source/config/lingucfg', 'unotools/source/config/pathoptions', 'unotools/source/i18n/resmgr',
                'unotools/source/misc/fontdefs', 'xmloff/source/core/xmlimp',
                'vcl/headless/CairoCommon', 'vcl/source/bitmap/BitmapTools',
                'vcl/source/font/PhysicalFontCollection',
                'vcl/source/helper/commandinfoprovider'}
    usable = {s for s, f, _ in units.values() if not f}
    if rewritten != expected or not rewritten <= usable:
        raise ValueError(('wrong source overlay', expected ^ rewritten, rewritten - usable))


def changed_sources(src, changed):
    for recipe in ('filter-requests251.py', 'paragraph-runs251.py', 'desktop-defaults251.py', 'addon-demand251.py', 'exchange-demand251.py', 'metadata-demand251.py',
                   'config-batch251.py', 'control-demand251.py', 'dispatch-work251.py',
                   'selection-label251.py', 'ui-storage251.py', 'document-events251.py',
                   'factory-fields251.py', 'format-items251.py', 'solar-depth251.py'):
        runpy.run_path(str(here/recipe))['apply'](src, changed)
    arguments = runpy.run_path(str(here.parent/'model-arguments.py'))
    arguments['consumers'](src, changed)
    arguments['pair_consumers'](src, changed, layered=True)
    runpy.run_path(str(here/'recovery-demand251.py'))['overlay'](changed)
    runpy.run_path(str(here.parent/'media-arguments.py'))['apply'](src, changed)
    runpy.run_path(str(here.parent/'drawing-defaults.py'))['apply'](src, changed)
    runpy.run_path(str(here.parent/'alpha-rows.py'))['apply'](src, changed)
    runpy.run_path(str(here.parent/'startup-tables.py'))['apply'](src, changed)
    runpy.run_path(str(here/'xml-storage-demand251.py'))['apply'](src, changed, compact=True)
    runpy.run_path(str(here.parent/'source-messages.py'))['apply'](src, changed)
    runpy.run_path(str(here.parent/'shape-hyphenation.py'))['apply'](src, changed)
    commands251 = runpy.run_path(str(here/'command-index251.py'))
    for recipe in ('path-storage251.py', 'access-cache251.py', 'drawing-demand251.py'):
        subprocess.run([sys.executable, here/recipe, src, changed], check=True)
    unit = Path('comphelper/source/misc/compbase.cxx')
    render = runpy.run_path(str(here.parent/'query-bases.py'))['desktop']
    (changed/unit).parent.mkdir(parents=True, exist_ok=True)
    with (changed/unit).open('x') as target:
        target.write(render((src/unit).read_text()))
    provider = Path('vcl/source/helper/commandinfoprovider.cxx')
    (changed/provider).parent.mkdir(parents=True, exist_ok=True)
    with (changed/provider).open('x') as target:
        target.write(commands251['provider']((src/provider).read_text()))


def command_sources(src, generated):
    runpy.run_path(str(here/'command-index251.py'))['generate'](generated, src)
    # The private factory accessor belongs to the merged desktop only.
    resolve = runpy.run_path(str(here/'factory-fields251.py'))['commands']
    unit = generated/'command-index251.cxx'
    unit.write_text(resolve(unit.read_text()))


def refresh_menus(generated):
    # The desktop source pack can contain the original 352 menu bodies.
    # Only replace those exact fragments. Reject any unreviewed variant.
    plan = generated/'menu-plan251.hxx'
    current_plan = (here/plan.name).read_bytes()
    if plan.exists() and plan.read_bytes() != current_plan:
        if sha256(plan.read_bytes()).hexdigest() != 'c2907c30fb50bb991f3d31478abd0a71dfc4961451a3df02840797aa441e5832':
            raise ValueError('unexpected menu plan header')
    plan.write_bytes(current_plan)
    for unit, part, stop, *accepted in (
            ('menubarmanager251.cxx', 'menu-plan251.inc', 'MenuBarManager::MenuBarManager(',
             '05be5aaaa964d2a89ebc2ccbd336648159f772744083fab5b9ac0bbee6c60d26',
             '4d5eec418429f297eb4de76476e5b4253f5640aed64f5724d945752ffdd0f12a',
             '96486338dde0b89c8a8f6beb9f0f6ea6fe4307118f3b62a1a55aa9db5a86b984',
             '44a9c1f19a940539747e61c6b93ecd0dec9f9bb457e42743c593c67dcade414c'),
            ('menudocumenthandler.cxx', 'menu-rows251.inc', 'void ReadMenuDocumentHandlerBase::initPropertyCommon(',
             '11ffef8507bdf9fe4d37424ad24d0d2fc7ed0757a58b0b0d089bee50419ad003',
             'e7981099be84c19fe75cb84b2f991de4c977c1ef1ac0d32ca1f11a60467a70e7',
             '94a607e28d3bb55deb52a76c78d4f9c9fd843959d21ed5bd01fb8e3517b337b5',
             '1d523001501a7471520d622016404353affc1fe93f2578fe2436ab3bcbeb8141',
             '88478c3dee7ef4da3a6ac3866dca9ea30829bae6992e53271608eebcada82343',
             'e927254e251c6c3546d009a0239b214b86929f1053b93b3141c199b4e2cfbca9',
             '9199f286d3285c7912aecd581b90402935ee05b844b122691fad9f059a080e74')):
        path = generated/unit
        source = path.read_text()
        current = (here/part).read_text()
        marker = current.splitlines()[1]
        if source.count(marker) != 1:
            raise ValueError(('review menu fragment', unit))
        start = source.index(marker) - len(current.splitlines(keepends=True)[0])
        end = source.index('\n'+stop, start)
        prior = source[start:end]
        if prior != current:
            if sha256(prior.encode()).hexdigest() not in accepted:
                raise ValueError(('unexpected menu fragment', unit))
            source = source[:start] + current + source[end:]
        if unit == 'menudocumenthandler.cxx':
            anchor = '#include <memory>'
            if source.count(anchor) != 1:
                raise ValueError('review menu reader includes')
            for header in ('algorithm', 'string', 'string_view'):
                directive = f'#include <{header}>'
                if directive not in source:
                    source = source.replace(anchor, directive + '\n' + anchor)
        if unit == 'menubarmanager251.cxx':
            # Fill is outside the embedded menu-plan fragment. Apply the
            # same scoped policy to archived and freshly generated managers.
            source = runpy.run_path(str(here/'menu-plan251.py'))['scope_policy'](source)
        path.write_text(source)


def refresh_motif(src, generated):
    # A captured source pack may predate the current form model.
    runpy.run_path(str(here/'selection-label251.py'))['check_builder'](src)
    layout = src/'framework/source/layoutmanager/layoutmanager.cxx'
    edit = runpy.run_path(str(here/'motif-layout251.py'))['edit']
    (generated/'layoutmanager.cxx').write_text(edit(layout.read_text()))
    # Regenerate generated widget methods from the pinned Weld headers.
    # An older capture can contain per-adapter dlsym calls.
    subprocess.run([sys.executable, '-B', 'owned251.py', generated.resolve()],
                   cwd=here, check=True)
    for header in ('form251.h', 'embedded-scroll251.hxx', 'embedded-strip251.hxx',
                   'embedded-canvas251.inc', 'canvas-owned251.hxx', 'canvas-read251.hxx', 'motif-builder251.hxx',
                   'owned251.hxx', 'message-model251.inc', 'commands-owned251.hxx', 'size-model251.inc'):
        shutil.copyfile(here/header, generated/header)


def refresh_text(src, generated, recipes=here, *, trial=True):
    runpy.run_path(str(recipes/'script-runs251.py'))['apply'](src, generated)
    if not trial:
        runpy.run_path(str(here/'layout-index251.py'))['control'](src,generated,recipes)
    # A captured fontconfig.cxx can predate the one-time language index.
    font = runpy.run_path(str(recipes.parent/'font-demand.py'))
    (generated/'fontconfig.cxx').write_text(font['discover']((src/font['fonts']).read_text()))
    # Recreate the AutoCorrect overlay from the current upstream source.
    # Older profile archives contain the pre-compaction implementation.
    ac = runpy.run_path(str(recipes/'input-demand251.py'))['autocorrect']
    words = ac((src/'editeng/source/misc/svxacorr.cxx').read_text())
    if trial:
        words = runpy.run_path(str(recipes/'stock-corrections251.py'))['apply'](src,words)
    (generated/'svxacorr.cxx').write_text(words)


def rebuild(pack, src, build, out, jobs):
    fixed, generated = pack/'fixed', out/'sources'
    work, units = inventory(fixed)
    if any(p.suffix == '.o' for p in files(pack)):
        raise ValueError('saved object in source pack')
    out.mkdir()
    shutil.copytree(pack/'sources', generated)
    refresh_text(src, generated)
    refresh_motif(src, generated)
    refresh_menus(generated)
    # Use the packaged command data with the current framework implementation.
    command_sources(src, generated)
    subprocess.run([sys.executable, here/'rdf-demand251.py',
                    src/'sfx2/source/doc/DocumentMetadataAccess.cxx',
                    generated/'DocumentMetadataAccess.cxx'], check=True)
    # Refresh the backup overlay even when starting from a prior profile pack.
    backup = runpy.run_path(str(here/'backup-memory251.py'))['edit']
    (generated/'backupfilehelper.cxx').write_text(backup(
        (src/'comphelper/source/misc/backupfilehelper.cxx').read_text()))
    subprocess.run([sys.executable, here/'config-demand251.py', '--sources', src,
                    generated/'config'], check=True)
    subprocess.run([sys.executable, here/'lingu-demand251.py', '--sources', src, generated/'language'],
                   check=True)
    tags = generated/'language/SmartTagMgr.cxx'
    copy(src/'svx/source/smarttags/SmartTagMgr.cxx', tags)
    subprocess.run([sys.executable, here.parent/'extension-policy.py', 'listeners',
                    generated/'language/lngsvcmgr.cxx', tags], check=True)
    dest = out/'profile'
    shutil.copytree(fixed, dest)
    for target, obj in work.items():
        copy(build/'workdir'/obj, dest/target)
    expected = {}
    for line in (pack/'profile.sha256').read_text().splitlines():
        value, name = line.split()
        if name in expected or not re.fullmatch(r'[a-f0-9]{64}', value):
            raise ValueError('invalid profile hash '+line)
        expected[name] = value
    if expected.keys() != {str(p) for p in files(dest)} | units.keys():
        raise ValueError('incomplete profile')
    for p in files(dest):
        if digest(dest/p) != expected[str(p)]:
            raise ValueError('changed input '+str(p))
    stems = {stem for stem, _, _ in units.values() if stem != '-'}
    table = recipes(stems, src, build, out/'commands')
    flags = native_flags(src, build)
    changed = out/'changed'
    changed_sources(src, changed)
    rewritten = {str(p.with_suffix('')) for p in files(changed) if p.suffix == '.cxx'}
    check_changed(rewritten, units)

    def compile_unit(name):
        stem, file, options = units[name]
        group, *modes = options.split('+')
        target = dest/name
        target.parent.mkdir(parents=True, exist_ok=True)
        cwd = src
        if group in ('gbuild', 'speed'):
            args = gbuild_unit(table, src, generated, changed, units[name], target)
        elif group in ('native', 'data', 'nss'):
            unit = generated/file
            cwd = unit.parent
            args = native(group, flags, src, build, stem, unit, table.get(stem))
            args.extend(['-c', unit.name, '-o', str(target)])
        else:
            raise ValueError(options)
        if file == 'menubarmanager251.cxx':
            args[1:1] = ['-I'+str(generated), '-I'+str(here)]
        if 'split' in modes:
            args.append('-ffunction-sections')
        log = out/'logs'/Path(name).with_suffix('.log')
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('x') as stream:
            status = subprocess.run(args, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
        if status.returncode:
            return 'failed'
        return 'matched' if digest(target) == expected[name] else 'different'

    with ThreadPoolExecutor(jobs) as pool, (out/'result').open('x') as report:
        running = {pool.submit(compile_unit, n):n for n in units}
        counts = {}
        for task in as_completed(running):
            status = task.result()
            counts[status] = counts.get(status, 0)+1
            print(status, running[task], file=report, flush=True)
    print(counts)
    if counts != {'matched':len(units)}:
        raise SystemExit('Review desktop objects before relinking')


if __name__ == '__main__':
    if len(sys.argv) == 6 and sys.argv[1] == 'capture':
        capture(*(Path(p).resolve() for p in sys.argv[2:]))
    elif len(sys.argv) == 7 and sys.argv[1] == 'build':
        rebuild(*(Path(p).resolve() for p in sys.argv[2:6]), int(sys.argv[6]))
    else:
        raise SystemExit('capture PROFILE BUILD GENERATED PACK | build PACK SRC BUILD OUT JOBS')
