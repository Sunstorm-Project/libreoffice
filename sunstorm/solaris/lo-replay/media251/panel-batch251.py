# SPDX-License-Identifier: MPL-2.0
"""Rebuild the X11 display, toolbar and C widget objects on the deployed 502 list."""
from collections import Counter
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
plugin = 'libvclplug_genlo.so'
old = '7a2ddc9c2ae1cf3ffcb2d29f02ed7c20e709feff1b7d3070310b2a28aaba4ac1'
icons = '2c5fbbe524361f13cf0042550b2bfa66fb4115770ddfbd391e9e6e6524e698f3'
units = ('native-panel.o','native-saldisp.o','fresh.o')


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def inventory(listing):
    paths = [Path(p) for p in listing.read_text().split()]
    if len(paths)!=33 or len(set(paths))!=33 or not all(p.is_absolute() for p in paths):
        raise ValueError('review native plugin list')
    names = Counter(p.name for p in paths)
    if any(names[s]!=1 for s in (*units,'wmadaptor.o','frame.o','native-drop251.o','fill251.o')):
        raise ValueError('review X11 and Motif objects')
    return paths


def compile_objects(paths, assets, root):
    if digest(assets/'icons251.h')!=icons or digest(assets/'toolbar251.hxx')!=digest(here/'toolbar251.hxx'):
        raise ValueError('unexpected toolbar assets')
    # Use the flags from the original native recipe without its global cwd
    # change, object generation or link into the shared build directory.
    recipe = (here/'native-gen251.sh').read_text()
    cxx = recipe[recipe.index('w=/tmp/check/workdir'):recipe.index('python3 native-gen251.py')]
    flags = recipe[recipe.index('cc=sparc-sun-solaris2.7-gcc'):recipe.index('"$cc" "${flags[@]}" -c native-panel.c')]
    src = {p.name:p.parent for p in paths if p.name in units}
    control,trial = root/'control',root/'trial'
    for folder in control,trial:
        folder.mkdir()
    # Keep the pixmap helper beside its generated, kit-verified icon table.
    for file in ('native-panel.c','native-panel.cxx','icon-pixmap251.h'):
        shutil.copyfile(here/file,trial/file)
    shutil.copyfile(assets/'icons251.h',trial/'icons251.h')
    for script,args in [('native-gen251.py',['--display',src['native-saldisp.o']/'gen251/saldisp.cxx']),('fill-panel251.py',[])]:
        subprocess.run([sys.executable,'-IB',here/script,*args],cwd=trial,check=True)
    previous = src['native-saldisp.o']/'native-saldisp.cxx'
    transformed = runpy.run_path(str(here/'display-colors251.py'))['transform'](previous.read_text())
    if transformed!=(trial/'native-saldisp.cxx').read_text():
        raise ValueError('unrelated display change')
    for name in units:
        if name=='fresh.o':
            source = 'fill-widget251.c'
            command = flags+'"$cc" "${flags[@]}" -I"$1" -c "$2" -o "$3"'
        else:
            source = Path(name).with_suffix('.cxx').name
            command = cxx+'''sparc-sun-solaris2.7-g++ "${flags[@]}" -I"$1" \
                -UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c "$2" -o "$3"'''
        for folder in control,trial:
            base = src[name] if folder==control else trial
            include = base if folder==control else here
            obj = folder/name
            subprocess.run(['bash','-euc',command,'bash',include,source,obj],cwd=base,check=True)
            if (digest(obj)==digest(src[name]/name))!=(folder==control):
                raise ValueError(('unexpected native object identity',obj))


def build(listing, assets, runtime, fonts, root, clip_probe=None):
    paths = inventory(listing)
    root.mkdir()
    compile_objects(paths,assets,root)
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1',SST251_SHARED_UNWIND=str(runtime))
    spec = importlib.util.spec_from_file_location('desktop251',here/'desktop251.py')
    d = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d)
    fc = runpy.run_path(str(here/'cairo251/one-font.py'))['fc']
    i, = [i for i,a in enumerate(d.archives) if a.name=='libfreetype.a']
    d.archives[i:i+1] = ['-Wl,--push-state,--as-needed',fonts/fc,'-Wl,--pop-state']
    d.flags = [*d.flags,'-Wl,-T,'+str(here/'readonly-frames251.ld')]
    d.deps = ['/opt/sysroot-build/usr/dt/lib/libXm.so.3','-lXt','-lX11',*d.deps]
    contract = runpy.run_path(str(here/'module-private251.py'))['contract']
    for tag in ('control','trial'):
        out = root/tag
        d.logs = out/'logs'
        d.logs.mkdir()
        d.liblists[plugin] = out/'objects.list'
        d.liblists[plugin].write_text(''.join(str(out/p.name if p.name in units else p)+'\n'
                                              for p in paths))
        if tag=='trial' and clip_probe is not None:
            # Diagnostic link only. Keep the original fill251.o and its
            # control link intact. The exact SPARC ABI is checked twice.
            symbol='_ZN11CairoCommon6invertEllll9SalInvertb'
            fill,=[p for p in paths if p.name=='fill251.o']
            imports=subprocess.check_output(['sparc-sun-solaris2.7-nm','-u',fill],text=True)
            if imports.split().count(symbol)!=1:
                raise ValueError('review the SPARC rectangular invert call')
            recipe=(here/'native-gen251.sh').read_text()
            flags=recipe[recipe.index('w=/tmp/check/workdir'):recipe.index('python3 native-gen251.py')]
            obj=out/'clip-probe.o'
            subprocess.run(['bash','-euc',flags+'sparc-sun-solaris2.7-g++ "${flags[@]}" '
                '-UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c "$1" -o "$2"',
                'bash',clip_probe,obj],cwd=out,check=True)
            d.flags=[*d.flags,'-Wl,--wrap='+symbol]
            with d.liblists[plugin].open('a') as listing_file:
                print(obj,file=listing_file)
        if d.link(plugin,out,omit={'libepoxy.so'}):
            raise RuntimeError((d.logs/plugin).read_text()[-1600:])
        subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/plugin],check=True)
        if (digest(out/plugin)==old)!=(tag=='control'):
            raise ValueError(('unexpected plugin identity',tag))
    deps,syms = contract(root/'control'/plugin)
    stage = runpy.run_path(str(here/'stage-integrated251.py'))
    for name in stage['panel_removed']:
        if name=='XmListAddItemUnselected':
            name+='@SUNW_1.2'
        if syms.pop((name,'FUNC','GLOBAL','DEFAULT',True,''),0)!=1:
            raise ValueError(('unexpected menu import',name))
    for name in stage['toolbar_imports']:
        # The Solaris 7 SDK versions the Motif API in the dynamic table.
        # Check its exact version here and the provider name at installation.
        if name in ('XmCreateSeparator','XmListAddItemsUnselected'):
            name+='@SUNW_1.2'
        syms[name,'FUNC','GLOBAL','DEFAULT',True,''] += 1
    for name in stage['choice_imports']:
        if name in ('rtl_ustr_compare_WithLength','cppu_unsatisfied_iquery_msg'):
            name+='@UDK_3_0_0'
        syms[name,'FUNC','GLOBAL','DEFAULT',True,''] += 1
    for name in stage['flat_commands']:
        if syms.pop((name,'FUNC','GLOBAL','DEFAULT',False,''),0)!=1:
            raise ValueError(('unexpected flat command export',name))
    for name in stage['nested_commands'] | stage['measurement_api'] | stage['capture_api']:
        syms[name,'FUNC','GLOBAL','DEFAULT',False,''] += 1
    for name in ('XmCreateMenuBar@SUNW_1.2',stage['global_dispatch'],'sst251_ui_v2'):
        if syms.pop((name,'FUNC','GLOBAL','DEFAULT',name!='sst251_ui_v2',''),0)!=1:
            raise ValueError(('unexpected prior toolbar ABI',name))
    for name in stage['live_imports']:
        version = ('@SUNW_1.2' if name in stage['live_providers']['libXm.so.3'] else
                   stage['live_string_versions'].get(name,''))
        obj = name in ('xmSeparatorWidgetClass','xmArrowButtonGadgetClass')
        syms[name+version,'OBJECT' if obj else 'FUNC','GLOBAL','DEFAULT',True,'0' if obj else ''] += 1
    for name in stage['line_slots']:
        syms[name,'OBJECT','WEAK','DEFAULT',False,'4'] += 1
    syms['sst251_ui_v4','FUNC','GLOBAL','DEFAULT',False,''] += 1
    actual_deps,actual = contract(root/'trial'/plugin)
    if (actual_deps,actual)!=(deps,syms):
        for what,delta in [('added',actual-syms),('removed',syms-actual)]:
            for entry,count in sorted(delta.items()):
                print('native contract',what,count,entry,flush=True)
        raise ValueError(('review native plugin contract',deps,actual_deps))
    (root/'SHA256SUMS').write_text(digest(root/'trial'/plugin)+'  trial/'+plugin+'\n')


def install(panel,inputs,sdk):
    stage = runpy.run_path(str(here/'stage-integrated251.py'))
    image = stage['audit']['Image']
    src = panel/'trial'/plugin
    dst = inputs/'native'/plugin
    receipt = panel/'SHA256SUMS'
    if (src.resolve()!=src or receipt.resolve()!=receipt or digest(dst)!=old
            or dst.is_symlink() or dst.stat().st_nlink!=1):
        raise ValueError('unexpected plugin baseline or path')
    value = digest(src)
    if value==old or receipt.read_text()!=value+'  trial/'+plugin+'\n':
        raise ValueError('stale native transfer')
    before,after = image(dst),image(src)
    stage['motif_contract'](before,after,[sdk,sdk.parents[1]/'dt/lib'])
    expected = (before.defs-stage['flat_commands']-{'sst251_ui_v2'}) | stage['live_exports'] | stage['nested_commands'] | stage['measurement_api'] | stage['capture_api']
    if (after.defs!=expected or not stage['nested_api'] <= after.defs
            or after.refs-before.refs!=(stage['toolbar_imports'] | stage['choice_imports'] | stage['live_imports'])
            or before.refs-after.refs!=(stage['panel_removed'] | stage['live_removed'])):
        raise ValueError('expected the current canvas and color release')
    shutil.copyfile(src,dst)
    if digest(dst)!=value:
        raise ValueError('native transfer did not match')


if __name__=='__main__':
    build(*(Path(x).resolve() for x in sys.argv[1:]))
