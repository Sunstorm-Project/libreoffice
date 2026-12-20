"""Consolidate the private FreeType archive into the existing Fontconfig DSO."""
from pathlib import Path
import os
import subprocess
import sys

fc = 'libfontconfig-lo.so.1.16.1'
plugin = 'libvclplug_genlo.so'
writer = 'libsw_writerfilterlo.so'
clients = (plugin, writer, 'libPresentationMinimizerlo.so','libuuilo.so','libembobj.so',
           'libemfiolo.so','libdesktopbe1lo.so','libforlo.so','libcanvasfactorylo.so',
           'libsddlo.so','libupdatefeedlo.so','libspllo.so','libscnlo.so','libemboleobj.so',
           'libucpimagelo.so')
core = 'libsofficeapp.so'


def build(base, ui, filters, version):
    work = Path.cwd()
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
    sys.path.insert(0,str(base))
    import desktop251 as desk
    desk.liblists[plugin] = ui/'native-gen.list'
    desk.liblists[writer] = filters/'writerfilter.list'
    deps = desk.deps.copy()
    original = desk.archives.copy()
    ft, = [a for a in original if a.name=='libfreetype.a']
    for mode in ('control','shared'):
        out = work/mode
        desk.logs = out/'logs'
        desk.logs.mkdir()
        desk.archives = original.copy()
        if mode=='shared':
            # Resolve only direct font callers. A DSO pulled in by a different
            # library's font imports must not become a new direct dependency.
            i = desk.archives.index(ft)
            desk.archives[i:i+1] = ['-Wl,--push-state,--as-needed',out/fc,'-Wl,--pop-state']
        for n in clients:
            desk.deps = (['/opt/sysroot-build/usr/dt/lib/libXm.so.3','-lXt','-lX11']
                         if n==plugin else [])+deps
            if desk.link(n,out,omit={'libepoxy.so'} if n==plugin else ()):
                raise RuntimeError((desk.logs/n).read_text()[-1400:])
            subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/n],check=True)
        items = (base/'inputs').read_text().split()
        if items.count(str(ft))!=1:
            raise ValueError('Review FreeType archive')
        if mode=='shared':
            items.remove(str(ft))
            old, = [p for p in items if p.endswith('/'+fc)]
            items[items.index(old)] = str(out/fc)
        (out/'inputs').write_text('\n'.join(items)+'\n')
        subprocess.run([*desk.flags,'-shared','-Wl,-Bsymbolic-functions,-soname,'+core,
                        '-Wl,--gc-sections,--version-script='+str(version),
                        '-Wl,--section-ordering-file='+str(base/'order.ld'),
                        '@'+str(out/'inputs'),'-o',out/core],check=True)
        subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/core],check=True)
        if mode=='control':
            for n, source in [(plugin,ui/'native-gen.so'),(writer,filters/'candidate'/writer),
                              (core,base/'linked'/core)]:
                subprocess.run(['cmp',source,out/n],check=True)
    for n in (core,fc,'libcairo-lo.so.2',*clients):
        print(n,*[(work/m/n).stat().st_size for m in ('control','shared')])


if __name__=='__main__':
    build(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))


def fonts(symbols):
    return {n for n in symbols if n.startswith(('FT_', 'TT_'))}


def select(root, selected, base, program, raw, image):
    """Check each original input before selecting the matching private relink."""
    provider = image(root/'shared'/fc)
    original = set()
    for n in (core, fc, 'libcairo-lo.so.2', *clients):
        old, new = (root/m/n for m in ('control','shared'))
        rel = program/n
        if n == core:
            if new.read_bytes() != (raw/n).read_bytes():
                raise ValueError('Raw core differs from shared font build')
        else:
            control = old.read_bytes()
            if n == 'libuuilo.so':
                # The base already contains the equal-length transfer bridge
                # edit. Staging applies it again to the new raw object.
                if control.count(b'libcurl.so.4\0') != 1:
                    raise ValueError('Review transfer client')
                control = control.replace(b'libcurl.so.4\0', b'lo_curl.so.4\0')
            if control != selected.get(rel,base/rel).read_bytes():
                raise ValueError('Unmatched font control: '+n)
        a,b = image(old),image(new)
        original.update(fonts(a.defs))
        if (a.needed != b.needed or a.weak_refs != b.weak_refs or
                a.defs-fonts(a.defs) != b.defs-fonts(b.defs) or
                not (b.refs-a.refs) <= fonts(provider.defs) or
                (n != fc and fonts(b.defs))):
            raise ValueError('Unexpected font relink: '+n)
        if n != core:
            selected[rel] = new
    if original != fonts(provider.defs):
        raise ValueError('FreeType API mismatch')


def verify(program, image):
    """Require one implementation and explicit linkage for every caller."""
    provider = image(program/fc)
    if not {'FT_Get_Glyph','FT_Init_FreeType','FT_GlyphSlot_Embolden'} <= provider.defs:
        raise ValueError('Incomplete private FreeType')
    for path in program.iterdir():
        if not path.is_file() or ('.so' not in path.name and path.name!='soffice.bin'):
            continue
        lib = image(path)
        if path.name!=fc and fonts(lib.defs):
            raise ValueError('Duplicate font symbols: '+path.name)
        calls = fonts(lib.refs | lib.weak_refs)
        if calls and (fc not in lib.needed or not calls <= provider.defs):
            raise ValueError('Unresolved font dependency: '+path.name)
