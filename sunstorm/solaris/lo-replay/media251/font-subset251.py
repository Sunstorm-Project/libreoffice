# SPDX-License-Identifier: MPL-2.0
"""Keep shaping in the desktop and move only the private HB subset archive."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
library = 'libsstsubset.so'
subset = 'objects/overlay/2925/libharfbuzz-subset.a'
core = 'objects/overlay/2926/libharfbuzz.a'
archives = {subset:'ecf7cffc287809a44905ae60eca8594fed26d436baa7ffa5ff368017c57dd7fd',
            core:'f433f4ef054030e172e55cd7628fce642e61d978a2085aa7ab688aebf44788d7'}
prefix = 'sst_hb_subset_v1_'
entry = prefix+'e02d5589344690c2e236'


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def symbols(text):
    defs,refs = set(),set()
    for line in text.splitlines():
        fields = line.split()
        if len(fields)<3:
            continue
        kind,name = fields[-2:]
        if kind=='U':
            refs.add(name)
        elif kind in ('W','R','V','T','D','B','S','C'):
            defs.add(name)
    return defs,refs-defs


def bridge(header,sub,hb):
    defs,refs = symbols(sub)
    shared,uses = symbols(hb)
    outer = sorted(re.findall(r'^hb_subset_\w+(?= \()',header,re.M))
    inner = sorted(refs & shared)
    require(len(set(outer))==len(outer)==30 and set(outer)==
            {n for n in defs if n.startswith('hb_subset_')}-{'hb_subset_serialize_or_fail'},
            'review public subset API')
    require(len(inner)==51 and not uses & defs and all(re.fullmatch(r'hb_\w+',n) for n in inner),
            'review shared shaping dependencies')
    signatures = {}
    for name in outer+inner:
        (result,params), = re.findall(r'^extern ([\w *]+)\n'+name+r'\s*\(([^;()]*)\);',header,re.M)
        args = [] if params=='void' else [re.search(r'(\w+)$',p.strip())[1] for p in params.split(',')]
        signatures[name] = (result, ' '.join(params.split()), ', '.join(args))
    # Both sides include the same header. The factory name binds the order,
    # signatures and the two exact archives, including their private ABI.
    token = prefix+sha256(repr((tuple(archives.values()),signatures)).encode()).hexdigest()[:20]
    def fields(names):
        return ''.join('    decltype(&::'+n+') '+n+';\n' for n in names)
    def init(names):
        return ',\n'.join('    &::'+n for n in names)
    common = '''#include <hb-subset.h>
namespace {
struct Shaping {
''' + fields(inner) + '''};
struct Subset {
''' + fields(outer) + '''};
}
'''
    provider = common + '''namespace {
const Shaping* shaping251;
const Subset subset251 = {
''' + init(outer) + '''
};
}
extern "C" __attribute__((visibility("default"))) const Subset* ''' + token + '''(const Shaping* api) {
    if (!api || (shaping251 && shaping251 != api)) return nullptr;
    shaping251 = api;
    return &subset251;
}
'''
    for name in inner:
        ret,params,args = signatures[name]
        provider += f'extern "C" {ret} {name}({params}) {{ return shaping251->{name}({args}); }}\n'
    loader = common + '''#include <osl/module.hxx>
#include <cstdio>
namespace {
const Shaping shaping251 = {
''' + init(inner) + '''
};
void anchor251() {}
struct Unavailable251 {};
const Subset* load251()
{
    osl::Module module;
    if (module.loadRelative(anchor251, "libsstsubset.so", SAL_LOADMODULE_NOW)) {
        using Factory = const Subset* (*)(const Shaping*);
        auto create = reinterpret_cast<Factory>(module.getFunctionSymbol("''' + token + '''"));
        auto* table = create ? create(&shaping251) : nullptr;
        if (table && ''' + ' &&\n            '.join('table->'+n for n in outer) + ''') {
            // Subset faces and user-data destructors can outlive an export.
            module.release();
            return table;
        }
    }
    throw Unavailable251();
}
const Subset* operations251()
{
    try {
        // C++ retries a failed local static initialization on the next call.
        static const Subset* const table = load251();
        return table;
    } catch (const Unavailable251&) {
        std::fputs("LibreOffice: missing or incompatible libsstsubset.so\\n", stderr);
        return nullptr;
    }
}
}
'''
    for name in outer:
        ret,params,args = signatures[name]
        loader += f'extern "C" __attribute__((visibility("default"))) {ret} {name}({params}) {{\n'
        if name in ('hb_subset_input_destroy','hb_subset_plan_destroy'):
            loader += f'    if (!{args}) return;\n'
        loader += f'    if (auto* table = operations251()) return table->{name}({args});\n'
        if ret!='void':
            loader += '    return {};\n'
        loader += '}\n'
    return token,loader,provider


def build(profile,dest):
    def nm(path):
        require(sha256((profile/path).read_bytes()).hexdigest()==archives[path],path)
        return subprocess.check_output(['sparc-sun-solaris2.7-nm','-A','-g',profile/path],text=True)
    src,work = Path('/src'),Path('/tmp/check')
    headers = work/'workdir/UnpackedTarball/harfbuzz/src'
    log = Path('/tmp/objects367.Ek26qYpA/release/desktop/commands')
    stem = 'vcl/source/font/PhysicalFontFace'
    desktop = runpy.run_path(str(here/'desktop-objects251.py'))
    flags = desktop['commands'](log,{stem},src,work)[stem]
    header = subprocess.check_output([flags[0],'-mcpu=v7','-m32','-E','-P','-I'+str(headers),
                                      '-xc++','-'],input='#include <hb-subset.h>\n',text=True)
    token,loader,provider = bridge(header,nm(subset),nm(core))
    require(token==entry, 'review subset call signatures')
    for key,text in [('client',loader),('provider',provider)]:
        source = dest/('subset-'+key+'.cxx')
        source.write_text(text)
        args = flags.copy()
        args[args.index('-c')+1] = str(source)
        args[args.index('-o')+1] = str(source.with_suffix('.o'))
        args[1:1] = ['-I'+str(headers)]
        args.extend(['-Os','-ffunction-sections','-fthreadsafe-statics'])
        subprocess.run(args,cwd=src,check=True)
    (dest/(library+'.map')).write_text('{ global: '+token+'; local: *; };\n')
    (dest/(library+'.objects')).write_text(str(dest/'subset-provider.o')+'\n'+str(profile/subset)+'\n')
    return token


if __name__=='__main__':
    print(build(*map(Path,sys.argv[1:])))
