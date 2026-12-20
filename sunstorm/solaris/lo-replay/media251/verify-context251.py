"""Move the original unsigned-package return before security context creation."""
from pathlib import Path
from textwrap import indent
import os
import shlex
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
unit = 'xmlsecurity/source/component/documentdigitalsignatures'
library = 'libxmlsecurity.so'


def transform(src):
    start = src.index('DocumentDigitalSignatures::ImplVerifySignatures(')
    init = src.index('    DocumentSignatureManager aSignatureManager(mxCtx, eMode);', start)
    stream = src.index('    // First check for the InputStream', init)
    xml = src.index('    XMLSignatureHelper& rSignatureHelper', stream)
    probe = src[stream:xml].rstrip()
    split = probe.index('    if ( !xInputStream.is() )')
    if (src[init:stream].count('aSignatureManager.init()') != 1
            or src[init:stream].count('if (!rxStorage.is())') != 1
            or probe.count('DocumentSignatureHelper::OpenSignatureStream(') != 1
            or 'aSignatureManager' in probe
            or not probe.endswith('if (!xInputStream.is() && aStreamHelper.nStorageFormat != embed::StorageFormats::OFOPXML)\n        return {};')):
        raise ValueError('review upstream ZIP, PDF and OOXML verification paths')
    # The no-storage path, including PDF, still initializes as before.
    setup, rest = src[init:stream].split('    if (!rxStorage.is())', 1)
    # A failing context used to take precedence over a failing stream
    # probe. Preserve that result, otherwise propagate the original error.
    return (src[:init] + probe[:split] + '    if (rxStorage.is())\n    {\n'
            + '        try\n        {\n' + indent(probe[split:], '        ')
            + '\n        }\n        catch (...)\n        {\n' + indent(setup, '        ')
            + '            throw;\n        }\n    }\n\n' + setup
            + '    if (!rxStorage.is())' + rest + src[xml:])


def build(commands, runtime, baseline):
    work = Path.cwd()
    src = Path('/src', unit+'.cxx')
    line, = [s for s in commands.read_text().splitlines() if ' -c $S/'+unit+'.cxx ' in s]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key, value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                       ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key, value)
    args = shlex.split(cmd)
    original = Path('/tmp/check/workdir/CxxObject', unit+'.o')
    if (args[args.index('-o')+1] != str(original) or '-fPIC' not in args
            or set(args) & {'&&', '-MF', '-MD', '-MMD'}):
        raise ValueError('review compile flags')
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1', SST251_SHARED_UNWIND=str(runtime))
    import desktop251 as desk
    desk.flags += ['-Wl,-T,'+str(here/'readonly-frames251.ld')]
    inputs = desk.liblists[library].read_text().split()
    if inputs.count(str(original)) != 1:
        raise ValueError('review verification service object list')
    for mode in ('control', 'candidate'):
        out = work/mode
        desk.logs = out/'logs'
        desk.logs.mkdir(parents=True)
        obj = out/original.name
        flags = args.copy()
        flags[flags.index('-o')+1] = str(obj)
        if mode == 'candidate':
            path = out/src.name
            path.write_text(transform(src.read_text()))
            flags[flags.index(str(src))] = str(path)
            flags.append('-I'+str(src.parent))
        sp.run(flags, cwd='/src', check=True)
        if mode == 'control':
            sp.run(['cmp', obj, original], check=True)
        desk.liblists[library] = out/'objects.list'
        desk.liblists[library].write_text('\n'.join(str(obj) if item == str(original) else item
                                                  for item in inputs)+'\n')
        if desk.link(library, out):
            raise RuntimeError((desk.logs/library).read_text()[-1000:])
        sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', out/library], check=True)
        if mode == 'control':
            sp.run(['cmp', out/library, baseline/library], check=True)
        print(mode, (out/library).stat().st_size, flush=True)


if __name__ == '__main__':
    build(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
