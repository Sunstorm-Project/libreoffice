"""Reproduce the four ordered links before sharing exception cleanup."""
from pathlib import Path
import os
import subprocess as sp
import sys

core, writer, calc, draw = 'libsofficeapp.so', 'libswlo.so', 'libsclo.so', 'libsdlo.so'
runtime = 'libstdc++.so.6'


def build(provider, fonts, sax, doc, view, slides, hint, version):
    work = Path.cwd()
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as d
    flags, start = d.flags, d.start
    inputs = (fonts/'shared/inputs').read_text().split()
    runs = Path(inputs[1])
    if runs.name != 'runs.o' or inputs.count(str(d.o/runtime)) != 2:
        raise ValueError('Review ordered runtime inputs')
    modes = ['control', 'shared']
    if os.getenv('SST251_READONLY_FRAMES') == '1':
        modes.append('readonly')
    for mode in modes:
        out = work/mode
        out.mkdir()
        d.logs = out/'logs'
        d.logs.mkdir()
        args = inputs.copy()
        extra = []
        os.environ.pop('SST251_SHARED_UNWIND', None)
        if mode != 'control':
            os.environ['SST251_SHARED_UNWIND'] = str(provider/runtime)
            args = [str(provider/runtime) if arg == str(d.o/runtime) else arg for arg in args]
            extra = ['-Wl,--wrap=_Unwind_Resume']
        d.flags = flags
        if mode == 'readonly':
            d.flags = [*flags, '-Wl,-T,'+str(Path(__file__).resolve().with_name('readonly-frames251.ld'))]
        mode_flags = d.flags
        (out/'inputs').write_text('\n'.join(args)+'\n')
        sp.run([*mode_flags, *extra, '-shared', '-Wl,-Bsymbolic-functions,-soname,'+core,
                '-Wl,--gc-sections,--version-script='+str(version),
                '-Wl,--section-ordering-file='+str(sax/'order.ld'),
                '@'+str(out/'inputs'), '-o', out/core], check=True)
        for name, base, omit in (
                (writer, view/'sw', {'libmsfilterlo.so','libicglo.so','libtextconversiondlgslo.so'}),
                (calc, sax, {'libicui18n.so.78','liborcus-parser-0.21.so.0','libtextconversiondlgslo.so'}),
                (draw, slides, {'libxmlsecurity.so','libicglo.so','libtextconversiondlgslo.so',
                                'libmsfilterlo.so','libooxlo.so'})):
            os.environ['SST251_RELATIVE_OBJECT'] = str(runs if name == calc else view/'runs.o')
            d.start = [*start, hint if name == calc else d.root/'preview-demand/hint.o']
            order = base/('draw.order' if name == draw else name+'.order')
            script = slides/'draw.map' if name == draw else doc/'candidate'/(name+'.map')
            d.flags = [*mode_flags, '-Wl,--gc-sections,--version-script='+str(script),
                       '-Wl,--section-ordering-file='+str(order)]
            d.liblists[name] = base/(name+'.list')
            if d.link(name, out, omit=omit):
                raise RuntimeError((d.logs/name).read_text()[-1000:])
        for name, original in ((core, fonts/'shared'), (writer, view/'candidate'),
                               (calc, sax/'linked'), (draw, slides)):
            sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/name],check=True)
            if mode == 'control':
                sp.run(['cmp',original/name,out/name],check=True)
            print(mode,name,(out/name).stat().st_size,flush=True)


if __name__ == '__main__':
    build(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
