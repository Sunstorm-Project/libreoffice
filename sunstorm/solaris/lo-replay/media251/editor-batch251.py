# SPDX-License-Identifier: MPL-2.0
"""Link all three editors, then regenerate placement in the private host copy."""
import argparse
import importlib.util
from hashlib import sha256
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
exe = 'soffice.bin'
adapter = 'libsofficeapp.so'
desktops = tuple(Path('desktop')/mode/exe for mode in ('control','trial'))
modules = ('sc','sw','sd')
libraries = tuple('lib'+app+'lo.so' for app in modules)
engines = tuple(Path('engine')/mode/name for mode in ('raw','visible') for name in libraries)
placed = tuple(Path('engine/placed')/name for name in libraries)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check_desktop_abi(previous, candidate):
    # Reject unreviewed template and provider changes before linking editors
    # or copying the suite. Staging still checks bindings and all consumers.
    stage = runpy.run_path(str(here/'resident-stage251.py'))
    old, new = (stage['Image'](path) for path in (previous, candidate))
    stage['cache_exports'](old.defs - new.defs, new.defs - old.defs)
    require(new.refs - old.refs == {'FcPatternGet', 'FcPatternAdd',
                                   'madvise', 'dladdr', 'dlclose', 'strrchr'}
            and old.refs - new.refs == {'FcGetLangs','FcStrSetDestroy','FcStrSetMember','FcPatternDuplicate'} and old.weak_refs == new.weak_refs,
            ('review desktop imports', candidate))


def relink(active, work, tables, visible, hint, runtime, streams):
    # desktop251 changes cwd during import. Resolve every input first and
    # isolate the link environment from the desktop and startup builds.
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1',SST251_SHARED_UNWIND=str(runtime),
                      SST251_RELATIVE_OBJECT=str(tables/'runs.o'))
    spec = importlib.util.spec_from_file_location('desktop251',here/'desktop251.py')
    desk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(desk)
    ops = runpy.run_path(str(here/'stream-init251.py'))
    contract = runpy.run_path(str(here/'module-private251.py'))['contract']
    overlays = runpy.run_path(str(here/'odf-editors251.py'))
    private = Path('/tmp/heat415.vUD5QOyd/narrow/editors')
    # Writer includes the 443 enum and 478 settings changes. Draw must
    # retain the 460 deferred scanner. Both supersede the 434 lists.
    writer = Path('/tmp/options478.TXyYdN5F/candidate4')
    draw = Path('/tmp/views460.1Z71T1kp/trial')
    odf = work/'odf'
    overlays['compile_editors'](odf,private)
    profiles = {
        'sc': (active,work/'calc/isolated-isolated',visible,hint,
               {'libicui18n.so.78','liborcus-parser-0.21.so.0','libtextconversiondlgslo.so','libforuilo.so'}),
        'sw': (writer/'ordered',writer/'ordered',Path('/tmp/writer319.Nsmj6PRE'),
               desk.root/'preview-demand/hint.o',
               {'libmsfilterlo.so','libicglo.so','libtextconversiondlgslo.so'}),
        'sd': (draw,draw,Path('/tmp/preview341.cxN1AoYh'),
               desk.root/'preview-demand/hint.o',
               {'libxmlsecurity.so','libicglo.so','libtextconversiondlgslo.so','libmsfilterlo.so','libooxlo.so'}),
    }
    flags = [*desk.flags,'-Wl,-T,'+str(here/'readonly-frames251.ld'),'-Wl,--gc-sections']
    start = desk.start

    def link(out, extra):
        desk.logs = out/'logs'
        desk.logs.mkdir(parents=True)
        desk.liblists[name] = objects/(name+'.list')
        desk.flags = [*flags,*extra,'-Wl,--version-script='+str(scope/'maps'/(name+'.map')),
                         '-Wl,--section-ordering-file='+str(objects/(name+'.ld')),
                         '-Wl,-Map='+str(out/(name+'.layout'))]
        if desk.link(name,out,omit=omit):
            raise RuntimeError((out/'logs'/name).read_text()[-1600:])
        result = out/(name+'.stripped')
        subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',result,out/name],check=True)
        return result

    for module in modules:
        name = 'lib'+module+'lo.so'
        active, base, visible, extra, omit = profiles[module]
        desk.start = [*start,extra]
        out = odf/module
        candidate = overlays['substitute'](module,base,odf,private)
        for mode,scope in [('raw',tables),('visible',visible)]:
            for label,objects in [('baseline',active),('candidate',candidate)]:
                folder = out/label/mode
                old = folder/'original'
                before = link(old,[])
                script = folder/'streams.ld'
                ops['prepare'](old/(name+'.layout'),script)
                reference = writer/'engine-links' if module=='sw' else streams
                expected = (reference/mode/module/'streams.ld').read_text()
                if label == 'candidate':
                    for prior,trial in overlays['replacements'](module,odf,private):
                        expected = expected.replace(str(prior)[:-1]+'[o]',str(trial)[:-1]+'[o]')
                require(script.read_text()==expected,
                        ('constructor ownership changed',module,label,mode))
                after = link(folder,['-Wl,-T,'+str(script)])
                ops['verify'](old/name,old/(name+'.layout'),folder/name,folder/(name+'.layout'))
                require(contract(before)==contract(after) and (digest(before)==digest(after))==(module=='sd'),
                        ('stream consolidation changed interface',label,mode))
            control = out/'baseline'/mode/(name+'.stripped')
            deps, old_symbols = contract(control)
            current, symbols = contract(after)
            removed = old_symbols-symbols
            added = symbols-old_symbols
            cleanup = '_ZN3svx20DropUnusedNamedItemsERKN3com3sun4star3uno9ReferenceINS3_10XInterfaceEEE'
            require(current==deps and not added and sum(removed.values())==1 and
                    all(key[0]==cleanup and key[4] for key in removed) and digest(after)!=digest(control),
                    ('review editor interface',module,mode,removed,added))


def link(work, previous, sdk, services, active, tables, visible, hint, runtime, streams, manifest, *, placement=None):
    uno = runpy.run_path(str(here/'uno-batch251.py'))
    stock = uno['package_inputs'](manifest)
    for key in desktops:
        require(digest(previous/'linked'/key.parent.name/exe)==stock[key],key)
        require(digest(previous/'linked'/key.parent.name/adapter)==stock[key.with_name(adapter)],adapter)
    subprocess.run(['bash',here/'desktop-relink251.sh',previous,work/'desktop/profile',sdk,
                    services,work/'linked'],check=True)
    desktop = work
    if placement is not None:
        placement_ops = runpy.run_path(str(here/'desktop-runs251.py'))
        desktop = placement_ops['replay'](work,sdk,services,placement)
    runpy.run_path(str(here/'feature-constructors251.py'))['verify_links'](previous,desktop)
    links = desktop/'linked'
    if placement is not None and (placement/'pool.json').is_file():
        links = runpy.run_path(str(here/'desktop-pool251.py'))['replay'](
            desktop,sdk,placement/'pool.json')
    for key in desktops:
        relative = key.parent.name+'/'+exe
        check_desktop_abi(previous/'linked'/relative, links/relative)
    relink(active,work,tables,visible,hint,runtime,streams)
    export = work/'editors'
    export.mkdir()
    lines = []
    for key in (*desktops,*engines):
        mode = key.parent.name
        if key in engines:
            folder = work/'odf'/key.name[3:5]
            require(digest(folder/'baseline'/mode/(key.name+'.stripped'))==stock[key],key)
            source = folder/'candidate'/mode/(key.name+'.stripped')
        else:
            source = links/mode/exe
        require(digest(source)!=stock[key],('stale link',key))
        (export/key).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,export/key)
        lines.append(f'{digest(source)}  {key}\n')
    (export/'SHA256SUMS').write_text(''.join(lines))


def verify(export, inputs, installed):
    lines = []
    for key in (*desktops,*engines):
        candidate = export/key
        require(candidate.resolve()==candidate and candidate.is_file() and candidate.stat().st_size,
                ('unsafe editor input',key))
        h = digest(candidate)
        require((digest(inputs/key)==h)==installed,('editor transfer',key))
        lines.append(f'{h}  {key}\n')
    require((export/'SHA256SUMS').read_text()==''.join(lines),'incomplete editor transfer')


def install(export, inputs, program):
    # Invoked only inside the unpublished clone. The ordering passes take
    # the complete engine group, including the unchanged desktop adapter.
    verify(export,inputs,False)
    engine = inputs/'engine'
    with tempfile.TemporaryDirectory(dir=inputs.parent) as tmp:
        for mode in ('baseline','candidate'):
            if mode=='candidate':
                for key in (*desktops,*engines):
                    shutil.copyfile(export/key,inputs/key)
            base = Path(tmp)/mode
            base.mkdir()
            prior = engine/'raw'
            for script in ('layout','demand','reuse'):
                out = base/script
                subprocess.run([sys.executable,'-IB',here/f'lookup-{script}251.py',prior,out],check=True)
                prior = out
            inventory = {f.name for f in (engine/'placed').iterdir()}
            require({f.name for f in prior.iterdir()}==inventory,'placement inventory changed')
            changed = {name for name in inventory if digest(prior/name)!=digest(engine/'placed'/name)}
            require(changed==(set(libraries) if mode=='candidate' else set()),('placement changed',mode,changed))
        for key in placed:
            shutil.copyfile(prior/key.name,inputs/key)
    verify(export,inputs,True)
    runpy.run_path(str(here/'check-class-runtime251.py'))['verify'](
        program,inputs/'desktop/control',inputs/'desktop/trial')


if __name__=='__main__':
    from inspect import signature
    parser = argparse.ArgumentParser()
    for key in signature(link).parameters:
        parser.add_argument('--placement' if key=='placement' else key,type=lambda p:Path(p).resolve())
    link(**vars(parser.parse_args()))
