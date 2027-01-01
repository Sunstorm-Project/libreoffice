# SPDX-License-Identifier: MPL-2.0
"""Replay the desktop text and path changes against a verified prior profile."""
import argparse
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
font_tags = runpy.run_path(str(here/'font-tags251.py'))
types = runpy.run_path(str(here/'type-desktop251.py'))
desktop = types['desktop']
# Only the units rebuilt with narrowed UNO definitions in the prior profile.
private_units = {'layoutmanager', 'shapeimport', 'xmlstyle', 'xmlimp', 'fltfnc', 'guisaveas', 'impedit2', 'zforlist', 'localedatawrapper', 'objmisc', 'uiconfigurationmanager', 'documentacceleratorconfiguration', 'ucbhelper', 'embeddedobjectcontainer', 'sdxmlexp', 'sdxmlimp', 'txtimp', 'txtparae', 'imagemanagerimpl', 'dlistimp', 'loadenv', 'print3', 'printdlg', 'iprcache', 'cairopixelprocessor2d', 'langtab', 'graphichelper', 'StylesPreviewWindow', 'xmlexp', 'lokhelper', 'dispatchwatcher', 'vclxtoolkit', 'menudocumenthandler', 'sfxbasemodel', 'app', 'appuno', 'SfxDocumentMetaData',
                 'fontsubstconfig', 'acceleratorconfiguration', 'SvxXTextColumns', 'SchXMLSeries2Context', 'modulemanager', 'autorecovery', 'pathsettings', 'substitutepathvars'}
digest = desktop['digest']
# Require the archived wrapper, reader and index before rebuilding the pair.
archive_digest = '9cd6575afa05709eb7e593b66a1c37142b56323002f02a119a699c94c1bd387e'
icon_unit = 'ImplImageTree'
prior_icons = {
    'ImplImageTree251.cxx':'ba336859e58164418704746c078525c0ce8d2802e7d92304e3e4fc552433a6d7',
    'indexed-icons251.inc':'0cfd44ba870d45e3a8a2a4896b4fd7ed30c4460b929665d71b9eb4789c4ee5bc',
    'icon-index251.hxx':'af5292697960a2d9a9830336435d55b1741f83626533e9365ae144bb946557bc',
}
form_unit = 'motif-builder251'
defaults = runpy.run_path(str(here/'desktop-defaults251.py'))
constructors = runpy.run_path(str(here/'feature-constructors251.py'))
xml = runpy.run_path(str(here/'xml-scopes251.py'))
languages = runpy.run_path(str(here/'desktop-languages251.py'))
dictionary = runpy.run_path(str(here/'dictionary-demand251.py'))
icons = runpy.run_path(str(here/'command-images251.py'))
image_stem = icons['manager']
wrapper_stem = icons['wrapper']
command_unit = icons['native']
odf_text = runpy.run_path(str(here/'odf-text251.py'))
draw_streams = runpy.run_path(str(here/'draw-streams251.py'))
doc_ui = runpy.run_path(str(here/'document-ui251.py'))
storage = runpy.run_path(str(here/'storage-demand251.py'))
colors = runpy.run_path(str(here/'document-colors251.py'))
numeric = runpy.run_path(str(here/'number-formats251.py'))
locales = runpy.run_path(str(here/'locale-discovery251.py'))
runs = runpy.run_path(str(here/'paragraph-runs251.py'))
requests = runpy.run_path(str(here/'filter-requests251.py'))
original_sources = {'xmloff/source/draw/shapeimport.cxx', 'xmloff/source/style/xmlstyle.cxx'} | set(requests['units']) | {runs['scanner']} | set(locales['units']) | {numeric['scanner'], colors['unit'], str(doc_ui['keys'])} | set(storage['units']) | set(draw_streams['sources']) | set(odf_text['sources']) | {wrapper_stem+'.cxx', image_stem+'.cxx', dictionary['unit'], languages['unit']} | {s+'.cxx' for s in xml['stems']} | defaults['units'].keys() | set(constructors['sources'])
dib = runpy.run_path(str(here/'dib-palette251.py'))
original_sources.add(dib['unit'])
original_units = {Path(f).stem for f in original_sources}
menu_unit = 'menubarwindow'
changed = original_units | {'layoutmanager',menu_unit, 'xmlimp', 'impedit2', 'objmisc', 'uiconfigurationmanager', 'lngsvcmgr', command_unit, 'loadenv', 'itemset', 'menudocumenthandler', 'appuno', 'sfxbasemodel', 'modulemanager', 'autorecovery', 'substitutepathvars', 'SfxDocumentMetaData', form_unit, icon_unit, 'impglyphitem', 'CommonSalLayout', 'TextLayoutCache', 'fontconfig', 'svxacorr', 'pathsettings'}
unchanged = {'fontcache', 'pathoptions'}


def unit_key(stem, file):
    # The SFX application and desktop application both compile app.cxx.
    if Path(stem).name in original_units and stem+'.cxx' not in original_sources:
        return stem
    if stem == '-' and file in (form_unit+'.cxx', command_unit+'.cxx'):
        return Path(file).stem
    return Path(stem).name


def forms(src, recipes, generated):
    runpy.run_path(str(here/"selection-label251.py"))["check_builder"](src)
    subprocess.run([sys.executable,'-IB',here/'motif-builder251.py','--source-only',src,
                    *([] if recipes==here else ['--archive508'])],
                   cwd=generated,check=True)
    builder = generated/'motif-builder251.cxx'
    expected = ('36c1a3716c49177a99894967929c0732779b6c7ae1143af2329be861739b13fe' if recipes==here
                else '7e3f29191a99c9cdaed05db08c04d6790a34764106a69248a781d0eb280cce4e')
    if digest(builder)!=expected:
        raise ValueError('unexpected Motif builder input')
    # Run each revision's adapter generator with its matching fragments.
    # The archived generator predates the source-root and adapters-only
    # switches. Skip only its separate file inventory scan.
    if recipes==here:
        subprocess.run([sys.executable,'-IB','owned251.py',generated.resolve()],cwd=here,
                       env={**os.environ,'SST251_UI_SOURCE':str(src),'SST251_ADAPTERS_ONLY':'1'},
                       check=True)
    else:
        # The 508 control exposes only the original assistant page predicate.
        builder.write_text(builder.read_text().replace('page->pageHost251()', 'page->wizardPage251()'))
        if digest(builder)!='62f026cd50329a599419edfdce7569a9867efa176cc0f623c13dfd952de119bf':
            raise ValueError('unexpected 508 Motif builder input')
        script = (recipes/'owned251.py').read_text()
        script = (script[:script.index('\nfiles=set()')] +
                  f'\nroot=P({str(src.resolve())!r})/"include/vcl/weld"\n' +
                  script[script.index('\nout=[]'):])
        subprocess.run([sys.executable,'-IB','-',generated.resolve()],cwd=recipes,
                       input=script,text=True,check=True)
        if digest(generated/'owned-adapters251.inc')!='e310b2f11e39143849e530b0d9d30d1bc0ec55299d932fac8ec4a620e9c19c1f':
            raise ValueError('unexpected 508 Weld adapters')
    pending = {'motif-builder251.cxx'}
    seen = set()
    while pending:
        name = pending.pop()
        seen.add(name)
        if name not in ('motif-builder251.cxx','owned-adapters251.inc'):
            shutil.copyfile(recipes/name,generated/name)
        includes = re.findall(r'(?m)^\s*#include "([\w.-]+\.(?:inc|hxx|h))"',
                              (generated/name).read_text())
        pending.update(set(includes)-seen)
    if 'owned-adapters251.inc' not in seen:
        raise ValueError('missing native adapters')
    return len(seen)-1


def menu_window(src, recipes, generated):
    # Generate just the actual menu owner. The archived native overlay also
    # rewrites global object lists. Give it a private single-object list.
    script = (recipes/'native-ui251.py').read_text()
    driver = script[:script.index("\noverlay('libvcllo'")]
    driver += "\noverlay('libvcllo','vcl/source/window',['menubarwindow'])\n"
    with tempfile.TemporaryDirectory(dir=generated.parent) as tmp:
        root = Path(tmp).resolve()
        listing = root/'LinkTarget/Library/libvcllo.so.objectlist'
        listing.parent.mkdir(parents=True)
        listing.write_text(str(root/'CxxObject/vcl/source/window/menubarwindow.o')+'\n')
        subprocess.run([sys.executable,'-IB','-',src.resolve(),root],cwd=root,
                       input=driver,text=True,check=True)
        shutil.copyfile(root/'menubarwindow251.cxx',generated/'menubarwindow251.cxx')


def sources(src, prior, out, archive, command_table):
    if digest(archive)!=archive_digest:
        raise ValueError('Colibre input mismatch')
    out.mkdir()
    for mode, recipes in [('control',prior), ('trial',here)]:
        root = out/mode
        generated = root/'sources'
        # Preserve the shared length table from the 508 dialog object.
        runpy.run_path(str(here.parent/'startup-tables.py'))['length_overlay'](src,root/'lengths')
        budget = runpy.run_path(str(recipes.parent/'cache-budget.py'))
        header = generated/budget['lru']
        header.parent.mkdir(parents=True)
        header.write_text(budget['charge_keys']((src/budget['lru']).read_text()))
        runpy.run_path(str(here/'recovery-demand251.py'))['paired'](src,root/'changed',recipes,mode=='control')
        manager = Path('framework/source/services/modulemanager.cxx')
        manager_text = runpy.run_path(str(recipes/'factory-fields251.py'))['manager']
        with (root/'changed'/manager).open('x') as stream:
            stream.write(manager_text((src/manager).read_text()))
        items = Path('svl/source/items/itemset.cxx')
        target = root/'changed'/items
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(runpy.run_path(str(recipes/'dispatch-work251.py'))['items']((src/items).read_text()))
        storage['apply'](src,root/'changed',control=mode=='control')
        runpy.run_path(str(here/'xml-storage-demand251.py'))['apply'](
            src,root/'changed',control=mode=='control')
        # Reproduce the language provider rewrite before applying the
        # package inspection change to the same document shell object.
        ops = runpy.run_path(str(recipes/'language-ops251.py'))
        misc = ops['transform']('objmisc',(src/'sfx2/source/doc/objmisc.cxx').read_text(),generated)
        (generated/'objmisc.cxx').write_text(misc if mode=='control' else storage['inspection'](misc))
        shutil.copyfile(recipes/'language-ops251.hxx',generated/'language-ops251.hxx')
        xml['apply'](src,root,control=mode=='control')
        draw_streams['apply'](src,root/'changed',control=mode=='control')
        odf_text['apply'](src,root/'changed',control=mode=='control')
        constructors['apply'](src,root/'changed',control=mode=='control')
        icons['apply'](src,root/'changed',mode=='control',command_table)
        doc_ui['apply'](src,root/'changed',mode=='control')
        shutil.copyfile(here/'pending-ui251.hxx',generated/'pending-ui251.hxx')
        defaults['apply'](src,root/'changed',control=mode=='control')
        dictionary['apply'](src,root,control=mode=='control')
        languages['apply'](src,root/'changed',control=mode=='control')
        runpy.run_path(str(recipes.parent/'media-arguments.py'))['apply'](src,root/'changed')
        with tempfile.TemporaryDirectory() as scratch:
            config = Path(scratch)/'config'
            subprocess.run([sys.executable,'-IB',recipes/'config-demand251.py','--sources',src,config],
                           check=True)
            language = Path(scratch)/'language'
            subprocess.run([sys.executable,'-IB',recipes/'lingu-demand251.py','--sources',src,language],
                           check=True)
            tags = language/'SmartTagMgr.cxx'
            shutil.copyfile(src/'svx/source/smarttags/SmartTagMgr.cxx',tags)
            runpy.run_path(str(recipes.parent/'extension-policy.py'))['adapt'](
                language/'lngsvcmgr.cxx',tags)
            for name in ('lngsvcmgr.cxx','lngsvcmgr.hxx'):
                desktop['copy'](language/name,generated/'language'/name)
            # The shared AutoCorrect accessor is declared only in this overlay.
            for rel in (Path(runs['engine']), Path('include/editeng/acorrcfg.hxx')):
                desktop['copy'](config/rel,generated/'config'/rel)
            for name in ('sfxbasemodel.cxx','printhelper.hxx'):
                rel = Path('sfx2/source/doc')/name
                desktop['copy'](config/rel,generated/'config'/rel)
        desktop['refresh_text'](src,generated,recipes,trial=mode=='trial')
        if mode=='trial':
            model = generated/'config/sfx2/source/doc/sfxbasemodel.cxx'
            model.write_text(doc_ui['model'](storage['model'](model.read_text())))
            font = generated/'fontconfig.cxx'
            font.write_text(font_tags['specialize'](font.read_text()))
        runpy.run_path(str(recipes/'metadata-demand251.py'))['apply'](src,root/'changed')
        subprocess.run([sys.executable,'-IB',recipes/'path-storage251.py',src,root/'changed'],
                       check=True)
        subprocess.run([sys.executable,'-IB',here/'indexed-icons251.py','--source-only',src,
                        *(['--control'] if mode=='control' else [])],
                       cwd=generated,check=True)
        subprocess.run([sys.executable,'-IB',recipes/'icon-index251.py',archive],
                       cwd=generated,check=True)
        shutil.copyfile(recipes/'indexed-icons251.inc',generated/'indexed-icons251.inc')
        framework = src/'framework'
        root_header = Path('uielement/rootitemcontainer.hxx')
        reader = generated/'menudocumenthandler.cxx'
        subprocess.run([sys.executable,'-IB',recipes/'menu-rows251.py',
                        framework/'source/fwe/xml'/reader.name,reader,
                        framework/'inc'/root_header,generated/root_header],check=True)
        if digest(generated/root_header)!='350089a07886137788f1d5907412030a963df4a45b55daeb9a6f01102ffcf23a':
            raise ValueError('review menu mutex owner')
        if mode=='control' and digest(reader)!='1f1f7178fb4a53d31acda96861c67511f90923aaf82000eb5d10bb4fcd7e7856':
            raise ValueError('review archived SAX reader')
        if mode=='trial':
            runpy.run_path(str(here/'menu-stock251.py'))['apply'](
                src,reader,root/'changed/framework/source/fwe/xml/menuconfiguration.cxx')
        requests['apply'](src,root/'changed',mode=='control')
        runs['apply'](src,root/'changed',mode=='control')
        locales['apply'](src,root/'changed',mode=='control')
        numeric['apply'](src,root/'changed',mode=='control')
        colors['apply'](src,root/'changed',mode=='control')
        dib['apply'](src,root/'changed',mode=='control')
        form_headers = forms(src,recipes,generated)
        menu_window(src,recipes,generated)
        layout = src/'framework/source/layoutmanager/layoutmanager.cxx'
        layout_edit = runpy.run_path(str(recipes/'motif-layout251.py'))['edit']
        (generated/'layoutmanager.cxx').write_text(layout_edit(layout.read_text()))
        if mode=='trial':
            for item in ('toolbar-source251.hxx','toolbar-source251.inc'):
                shutil.copyfile(recipes/item,generated/item)
        if mode=='control' and any(digest(generated/k)!=v for k,v in prior_icons.items()):
            raise ValueError('non-reproducible Colibre control')
    left, right = out/'control', out/'trial'
    files = set(desktop['files'](left))
    additions = {Path('sources')/f for f in (
        'embedded-panel251.hxx','entry-tree-choice251.hxx','fragment-model251.inc',
        'list-search251.inc','wizard-model251.inc','toolbar-source251.hxx','toolbar-source251.inc')}
    if files & additions or files | additions != set(desktop['files'](right)):
        raise ValueError('different source inventories')
    units = {f.stem:f for f in files if f.suffix=='.cxx'}
    units[menu_unit] = units.pop('menubarwindow251')
    units[icon_unit] = units.pop('ImplImageTree251')
    if units.keys()!=changed|unchanged or len(files)+len(additions)!=len(units)+21+form_headers:
        raise ValueError(('unexpected desktop sources',files))
    delta = {f for f in files if digest(left/f)!=digest(right/f)}
    headers = {Path('sources')/f for f in (budget['lru'],'indexed-icons251.inc','icon-index251.hxx')}
    headers.update(Path('sources')/f for f in ('motif-builder251.hxx','owned251.hxx','message-model251.inc','owned-adapters251.inc',
        'form251.h','hierarchy251.hxx','columns251.hxx','commands-owned251.hxx','combo-pack251.inc',
        'combo-state251.hxx'))
    headers.add(Path('changed')/icons['resolver'].with_suffix('.hxx'))
    headers.add(Path('changed')/doc_ui['header'])
    headers.add(xml['header'])
    headers.add(dictionary['header'])
    if delta!={units[k] for k in changed}|headers:
        raise ValueError(('review generated desktop changes',delta))
    print('changed sources',*sorted(delta),flush=True)
    return units


def check_controls(rows):
    rows = list(rows)
    menu = 'objects/overlay/0408/menubarwindow251.o'
    if [value for name,value in rows if name==menu] != [
            '9a28816e8d9b821eb05803915c1ed9c8b4c04a80b31d352975ee010ec2fa6f66']:
        raise ValueError('unexpected 508 menu bar control')
    layout = 'objects/overlay/2093/layoutmanager.o'
    if [value for name,value in rows if name==layout] != [
            '57c5e0e55ed48f1c4706d559c6bc94b51b99dc189513fa57035e82efa83a4a90']:
        raise ValueError('unexpected 508 layout manager control')
    rows = [(name,value) for name,value in rows if name not in (layout,menu)]
    # Sorted sha256sum records for the selected objects in the 508 profile.
    manifest = ''.join(f'{value}  {name}\n' for name,value in rows)
    if sha256(manifest.encode()).hexdigest()!='72774800ca2a7090d83e48be95e156e7386576be6d0211d188df021558a2e998':
        raise ValueError('desktop control set differs from 508')


print_stem = 'vcl/source/gdi/print3'
stock = xml['stock'] | {print_stem, image_stem, wrapper_stem}


def desktop_inventory(profile):
    units = xml['inventory'](desktop,profile)
    fixed = desktop['inventory'](profile)[0]
    for stem in (print_stem, image_stem, wrapper_stem):
        name = 'objects/CxxObject/'+stem+'.o'
        if name not in fixed or name in units:
            raise ValueError(('review stock desktop controller', stem))
        units[name] = (stem,None,'speed')
    return units


def preflight(profile, commands, private):
    if (digest(profile/'body')!='72a7333c560806d74695154b070d78ddba083c2cfc2effaf2ff0bf8d44af4a43'
            or digest(commands)!='13990303089df5b1e89d27ca023f154eb443c842630005653de7e0c2e2fc6e01'):
        raise ValueError('desktop link inputs or compiler log differ from 508')
    inventory = desktop_inventory(profile)
    names = sorted(name for name,(stem,file,_) in inventory.items() if unit_key(stem,file) in changed)
    routed = {unit_key(*inventory[n][:2]) for n in names if (private/'trial'/n).is_file()}
    if routed != private_units or not all((private/d).is_dir() for d in ('inline','normal')):
        raise ValueError(('review private UNO headers', sorted(routed)))
    check_controls((name,digest(profile/name)) for name in names)


def verify_receipt(receipt):
    rows = []
    for line in receipt.read_text().splitlines():
        old,new,name = line.split('\t')
        if not re.fullmatch('[0-9a-f]{64}',new) or old==new:
            raise ValueError(('invalid desktop replacement',name))
        rows.append((name,old))
    check_controls(rows)


def verify_render_inputs(src, build):
    # The compact cache covers Cairo's resolved FreeType path. Recheck
    # which fields are consumed and which SyncPattern supplies on updates.
    font_tags['verify_source'](build/'workdir/UnpackedTarball/fontconfig')
    generic = src/'vcl/unx/generic'
    for path, expected in (
            (build/'workdir/UnpackedTarball/cairo/src/cairo-ft-font.c',
             'e8d7b8c008a4b1df3d439a00de22961bb2eb52f9332d4a1036de5dd96324bce8'),
            (generic/'gdi/cairotextrender.cxx',
             '51167f125f90698705a3ad144ce91bc9e4dd8da00ad7a8776060ae34ad5b5379'),
            (generic/'glyphs/freetype_glyphcache.cxx',
             '5013efcbdb6ff029ee5f7baa0172bc06df71b65b0144a6dbcc54ce4991582d0f'),
            (generic/'fontmanager/fontconfig.cxx',
             '7bad362f890f737e5169e775d46ce484ecf0a552a655bf2415e9e755dc9e85c1')):
        if digest(path) != expected:
            raise ValueError(('review Cairo render option fields',path))


def rebuild(src, build, commands, profile, out, units, jobs, private):
    # Reject links before making a copy rather than following an external
    # target while populating the next profile.
    for _ in desktop['files'](profile):
        pass
    inventory = desktop_inventory(profile)
    selected = {}
    for name, unit in inventory.items():
        stem, file, options = unit
        key = unit_key(stem,file)
        if key not in changed:
            continue
        source = Path('sources')/file if file else Path('changed')/(stem+'.cxx')
        split = stem not in stock and key not in (command_unit,'lngsvcmgr')
        if source != units[key] or key in selected or options.endswith('+split') != split:
            raise ValueError(('ambiguous profile input',name,source))
        selected[key] = name
    if selected.keys()!=changed:
        raise ValueError(('missing desktop objects',changed-selected.keys()))
    names = sorted(selected.values())
    native = {selected[k]:desktop['native_flags'](src,build,k.removesuffix('251'))
              for k in (icon_unit,form_unit,menu_unit)}
    if any(inventory[n][2]!='native+split' for n in native):
        raise ValueError('unexpected native compiler options')
    if inventory[selected['lngsvcmgr']][2] != 'native':
        raise ValueError('unexpected linguistic manager compiler options')
    native[selected['lngsvcmgr']] = desktop['native_flags'](src,build,'lngsvcmgr')
    if inventory[selected[command_unit]][2] != 'native':
        raise ValueError('unexpected catalog compiler options')
    native[selected[command_unit]] = desktop['native_flags'](src,build,'command-index')
    table = xml['commands'](desktop,commands,{inventory[n][0] for n in names if n not in native}-{print_stem,image_stem,wrapper_stem},src,build)
    # Match stock gbuild flags from the same library. Controls must
    # reproduce both archived objects before the trial can replace them.
    for stem, sibling in ((print_stem,'vcl/source/window/printdlg'),
                          (wrapper_stem,'framework/source/fwe/xml/menuconfiguration'),
                          (image_stem,'framework/source/fwe/xml/menuconfiguration')):
        args = table[sibling].copy()
        args[args.index('-c')+1] = str(src/(stem+'.cxx'))
        args[args.index('-o')+1] = str(build/'workdir/CxxObject'/(stem+'.o'))
        table[stem] = args

    def compile_pair(name):
        for mode in ('control','trial'):
            root = out/mode
            obj = root/name
            obj.parent.mkdir(parents=True,exist_ok=True)
            if name in native:
                source = root/'sources'/inventory[name][1]
                cwd = source.parent
                args = [desktop['compiler'],*native[name],'-c',source.name,'-o',str(obj)]
                if inventory[name][2].endswith('+split'):
                    args.append('-ffunction-sections')
            else:
                cwd = src
                # These objects used the original gbuild source path in 508.
                # Keep __FILE__ and quoted header search paths identical.
                key = unit_key(*inventory[name][:2])
                original = mode=='control' and key in original_units
                overlay = private/'normal' if key in private_units else None
                args = types['command'](table,src,build,None if original else root,
                                        inventory[name],obj,overlay)
                if mode=='trial' and key in ('imagemanager','imagemanagerimpl','CommandImageResolver',
                                                'uiconfigurationmanager','documentacceleratorconfiguration','sfxbasemodel'):
                    args.extend(['-iquote',str(root/'sources')])
                if key=='printdlg':
                    args.insert(1,'-I'+str(root/'lengths/include'))
                # Kit diagnostics expand __FILE__ in the generated source.
                # Match the archived control even across private build roots.
                if mode=='trial' and key in ('shapeimport','sdxmlexp','sdxmlimp','txtimp','txtparae','print3','printdlg','genprnpsp','langtab','lokhelper','graphichelper','StylesPreviewWindow','xmlexp','tablestylesparser','zformat','zforscan','syslocale','localedatawrapper','zforlist',
                'cairopixelprocessor2d','dlistimp','iprcache','EnumContext','fontcharmap','DocWindow','ITiledRenderable'):
                    args.insert(1,f"-fmacro-prefix-map={root/'changed'}={src}")
                if mode=='trial' and inventory[name][0] in xml['stems']:
                    args.insert(1,'-I'+str(root/'reader'))
            diagnostic=obj.with_suffix('.log')
            try:
                with diagnostic.open('xb') as log:
                    subprocess.run(args,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True)
            except subprocess.CalledProcessError:
                # The disposable worker removes its logs when the batch exits.
                lines=diagnostic.read_text(errors='replace').splitlines()[-60:]
                print(mode,name,'\n'+'\n'.join(line[:450] for line in lines),file=sys.stderr,flush=True)
                raise
            if mode=='trial' and inventory[name][0]+'.cxx'==dib['unit']:
                dib['retain_placement'](obj)
            if (digest(obj)==digest(profile/name)) != (mode=='control'):
                raise ValueError(('unexpected object identity',mode,name))

    with ThreadPoolExecutor(jobs) as pool:
        pending = [pool.submit(compile_pair,name) for name in names]
        for task in pending:
            task.result()
    # Build the private profile in one copy pass. No hard links back to
    # the baseline, which must remain usable for independent verification.
    old = {name:digest(profile/name) for name in names}
    if any(old[n]!=digest(out/'control'/n) for n in names):
        raise ValueError('profile changed during compilation')
    def install(source,dest):
        name = str(Path(source).relative_to(profile))
        if name in old:
            return shutil.copyfile(out/'trial'/name,dest)
        return shutil.copy2(source,dest)
    target = out/'profile'
    shutil.copytree(profile,target,copy_function=install,symlinks=True)
    pool_api=runpy.run_path(str(here/'command-pool251.py'))
    (target/'pool.bin').write_bytes(pool_api['upgrade']((profile/'pool.bin').read_bytes()))
    with (out/'objects.tsv').open('x') as receipt:
        for name in names:
            new = digest(target/name)
            if new!=digest(out/'trial'/name) or old[name]!=digest(profile/name):
                raise ValueError(('incorrect replacement',name))
            print(old[name],new,name,sep='\t',file=receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('src','prior_media','out'):
        parser.add_argument(arg,type=lambda s: Path(s).resolve())
    parser.add_argument('--build',nargs=3,type=lambda s: Path(s).resolve(),
                        metavar=('BUILD','COMMANDS','PROFILE'))
    parser.add_argument('--private',type=lambda s:Path(s).resolve())
    parser.add_argument('--archive',required=True,type=lambda s:Path(s).resolve())
    parser.add_argument('--command-table', type=lambda s:Path(s).resolve(),
                        default=Path('/out/media251/command-table251.inc'))
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    if args.build and args.out.is_relative_to(args.build[2]):
        parser.error('output must be outside the prior profile')
    if args.build:
        if not args.private:
            parser.error('--build requires --private for prior UNO headers')
        verify_render_inputs(args.src,args.build[0])
        preflight(args.build[2],args.build[1],args.private)
    units=sources(args.src,args.prior_media,args.out,args.archive,args.command_table)
    if args.build:
        rebuild(args.src,*args.build,args.out,units,args.jobs,args.private)
        verify_receipt(args.out/'objects.tsv')
