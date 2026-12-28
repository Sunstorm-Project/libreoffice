# SPDX-License-Identifier: MPL-2.0
"""Move bibliography provisioning from each fresh profile to its registered URL."""
from hashlib import sha256
from pathlib import Path
import os
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
name = 'libdbalo.so'
stem = 'dbaccess/source/core/dataaccess/databaseregistrations'
marker = 'biblio.pending251'
original = '20ea34763469216fea397f3009d4d767c5158806cfb183ad10d7276d12fca245'
presets = {
    'biblio.odb':'c3dd4e9008be33cdede3abf822e9b748a201704adf95aad92ab894dd98b3fe85',
    'biblio/biblio.dbf':'aefc2bb614c2e307870405e0fd72f4a22cf794c396a73ce0551f18a478e80ed2',
    'biblio/biblio.dbt':'3ab142231d8075fdd02c95a691ddce590e0f81450744cb87ca610fd06d75cac1',
}


def adapt(text):
    header = '#include "databaseregistrations.hxx"'
    lookup = '        sLocation = SvtPathOptions().SubstituteVariable( sLocation );'
    if text.count(header)!=1 or text.count(lookup)!=1:
        raise ValueError('review registered database lookup')
    text = text.replace(header,header+'''
#include <osl/file.hxx>
#include <osl/thread.h>
#include "bibliography251.hxx"''')
    return text.replace(lookup,'''        const bool sample251 = sLocation == u"$(userurl)/database/biblio.odb";
        SvtPathOptions paths251;
        sLocation = paths251.SubstituteVariable(sLocation);
        if (sample251)
        {
            const OUString user = paths251.SubstituteVariable(u"$(userurl)"_ustr);
            if (!user.startsWith("file://"))
                throw RuntimeException(u"Cannot locate bibliography profile"_ustr);
            const OUString folder = user + "/database";
            if (sLocation == folder + "/biblio.odb")
            {
                auto native = [](const OUString& url) {
                    OUString path;
                    // Keep the conversion seed private to this provider.
                    static constexpr rtl::OStringLiteral empty251("");
                    OString bytes(empty251);
                    if (osl::FileBase::getSystemPathFromFileURL(url, path) != osl::FileBase::E_None
                        || !path.convertToString(&bytes, osl_getThreadTextEncoding(),
                                RTL_UNICODETOTEXT_FLAGS_UNDEFINED_ERROR |
                                RTL_UNICODETOTEXT_FLAGS_INVALID_ERROR)
                        || bytes.indexOf(char(0)) != -1)
                        throw RuntimeException(u"Invalid bibliography path"_ustr);
                    return std::string(bytes.getStr(), bytes.getLength());
                };
                const OUString base = paths251.SubstituteVariable(u"$(insturl)"_ustr);
                if (!base.startsWith("file://")
                    || !bibliography251::provision(native(base), native(folder)))
                    throw RuntimeException(u"Cannot install the sample bibliography"_ustr);
            }
        }''')


def relocate(selected):
    root = Path('libreoffice/presets/database')
    dest = Path('libreoffice/share/bibliography251')
    if root/marker in selected or any(dest in f.parents for f in selected):
        raise ValueError('existing bibliography overlay')
    for leaf,h in presets.items():
        if sha256(selected[root/leaf].read_bytes()).hexdigest()!=h:
            raise ValueError(('review sample data',leaf))
    for leaf in presets:
        selected[dest/leaf] = selected.pop(root/leaf)
    selected[root/marker] = here/marker


def validate(prior, candidate):
    if sha256(prior).hexdigest()!=original or marker.encode() not in candidate:
        raise ValueError('review registered database provider')
    frames = runpy.run_path(str(here/'check-readonly-frames251.py'))
    elf = frames['Elf']
    contract = runpy.run_path(str(here/'shared-unwind251.py'))['contract']
    a,b = elf(prior),elf(candidate)
    frames['normalized'](b,True)
    if contract(a)!=contract(b) or a.bytes('.text')==b.bytes('.text'):
        raise ValueError('changed database ABI or stale lookup')


def build(provider,out):
    src,work = Path('/src'),Path('/tmp/check')
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1',
                      SST251_SHARED_UNWIND=str(provider/'libstdc++.so.6'))
    sys.path.insert(0,str(here))
    import desktop251 as desk
    recipe = runpy.run_path(str(here/'desktop-objects251.py'))
    out.mkdir()
    table = recipe['recipes']({stem},src,work,out/'commands',['dba'])
    prior = desk.liblists[name].read_text().split()
    old, = [p for p in prior if p.endswith('CxxObject/'+stem+'.o')]
    desk.flags = [*desk.flags,'-Wl,-T,'+str(here/'readonly-frames251.ld')]
    for mode in ('baseline','shared'):
        root = out/mode
        desk.logs = root/'logs'
        desk.logs.mkdir(parents=True)
        obj = root/'databaseregistrations.o'
        if mode=='shared':
            (root/'databaseregistrations.cxx').write_text(adapt((src/(stem+'.cxx')).read_text()))
        args = recipe['gbuild_unit'](table,src,root,root,
                  (stem,'databaseregistrations.cxx' if mode=='shared' else '','speed'),obj)
        if mode=='shared':
            args.append('-I'+str(here))
        subprocess.run(args,check=True)
        if mode=='baseline':
            subprocess.run(['cmp',old,obj],check=True)
        desk.liblists[name] = root/'objects.list'
        desk.liblists[name].write_text(' '.join(str(obj) if p==old else p for p in prior)+'\n')
        if desk.link(name,root):
            raise RuntimeError((desk.logs/name).read_text()[-1500:])
        subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',root/name],check=True)
    validate((out/'baseline'/name).read_bytes(),(out/'shared'/name).read_bytes())


if __name__=='__main__':
    build(*(Path(x).resolve() for x in sys.argv[1:]))
