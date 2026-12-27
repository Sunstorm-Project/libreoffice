"""Relink the desktop in a separate tree. Default pass is diagnostic only."""
import os,sys,re,shutil,tempfile,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path as P
os.chdir('/tmp/check')
m=P('/out/media251')
local_calls=os.environ.get('SST251_LOCAL_CALLS')=='1'
root=P('/tmp/desktop251-local' if local_calls else '/tmp/desktop251')
o=root/'lib'
logs=root/'log'
for d in (o,logs): d.mkdir(exist_ok=True,parents=True)
old=P('instdir/program')
u=P('/tmp/lo-sdk251/usr')
dirs=[u/'lib',u/'openwin/lib']
cc='sparc-sun-solaris2.7-gcc'
def crt(n): return sp.check_output([cc,'-print-file-name='+n+'.o'],text=True).strip()
def stage_library(source,destination):
    # Cache only diagnostic staging copies. Include both identities so a
    # different recipe writing the same SONAME invalidates this entry.
    def identity(path):
        st=path.stat()
        return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    stamp=destination.with_name('.'+destination.name+'.source')
    before=identity(source)
    if local_calls and not os.getenv('SST251_FORCE_STAGE'):
        try:
            if stamp.read_text()==repr((str(source),before,identity(destination))):
                return
        except FileNotFoundError:
            pass
    with tempfile.TemporaryDirectory(dir=destination.parent) as stage:
        tmp=P(stage)/'copy'
        shutil.copyfile(source,tmp)
        current=identity(source)
        if current!=before:
            # Shared files may materialize on read. Require an exact byte
            # match and stable metadata throughout the verification pass.
            sp.run(['cmp',source,tmp],check=True)
            if identity(source)!=current:
                raise RuntimeError(f'Unstable library during verification: {source}')
            before=current
        if tmp.stat().st_size!=before[2]:
            raise RuntimeError(f'Incomplete library copy: {source}')
        inode=tmp.stat().st_ino
        tmp.replace(destination)
        if local_calls:
            after=identity(destination)
            if after[1]!=inode:
                raise RuntimeError(f'Concurrent library replacement: {destination}')
            marker=P(stage)/'stamp'
            marker.write_text(repr((str(source),before,after)))
            marker.replace(stamp)

core=set()
for sub in ('combined','cairo251','icu251','external251','xml251','filters251','nss251'):
    for lib in (m/sub).glob('lib*.so*'):
        if lib.is_file() and re.fullmatch(r'lib.*\.so(?:\.\d+)*',lib.name):
            stage_library(lib,o/lib.name)
            core.add(lib.name)
lt=P('workdir/LinkTarget')
liblists={f.name[:-11]:f for f in (lt/'Library').glob('*.objectlist') if (old/f.name[:-11]).exists() and f.name[:-11] not in core}
liblists['soffice.bin']=lt/'Executable/soffice.bin.objectlist'
if os.environ.get('SST251_STREAM')=='16': liblists['libcomphelper.so']=m/'stream251.list'
if os.environ.get('SST251_TAG')=='1': liblists['libi18nlangtag.so']=m/'tag251.list'
if (m/'gen251/objects.list').exists(): liblists['libvclplug_genlo.so']=m/'gen251/objects.list'
flags=[cc,'-mcpu=v7','-nostdlib',*['-L'+str(d) for d in dirs],'-Wl,--eh-frame-hdr,-z,defs,-z,text,-rpath-link,'+':'.join(map(str,dirs+[o])),*(m/'mutex/wrap.flags').read_text().split(),'-Wl,--wrap=sem_trywait']
deps=[o/'libstdc++.so.6',o/'libsolcompat.so.1','-lposix4','-lpthread','-lthread','-ldl','-lnsl','-lsocket','-lm','-lc','-lw','-lgcc_eh','-lgcc']
start=[crt('crti'),crt('crtbeginS')]
end=[crt('crtendS'),crt('crtn')]
ut=P('workdir/UnpackedTarball')
archives=sorted((lt/'StaticLibrary').glob('*.a'))
for sub in 'argon2 hunspell libexttextcat libnumbertext mythes hyphen libepubgen libpagemaker libabw libcdr libfreehand libmspub libqxp libvisio libzmf xmlsec libebook harfbuzz libtiff'.split():
    archives.extend(sorted((ut/sub).rglob('*.a')))
archives.extend(ut/p for p in ['freetype/objs/.libs/libfreetype.a','libwebp/src/.libs/libwebp.a','libwebp/src/mux/.libs/libwebpmux.a','libwebp/sharpyuv/.libs/libsharpyuv.a','libwebp/src/demux/.libs/libwebpdemux.a'] if (ut/p).exists())
def module_hint(out, source):
    obj=out/'hint.o'
    sp.run([cc,'-mcpu=v7','-Os','-fPIC','-Wall','-Werror','-nostdinc','-isystem',
            sp.check_output([cc,'-print-file-name=include'],text=True).strip(),
            '-isystem',u/'include','-c',source/'module-advice251.c','-o',obj],check=True)
    return obj


def start_for(name, objects):
    runs = os.environ.get('SST251_RELATIVE_OBJECT')
    if not runs or name not in ('libsofficeapp.so', 'libswlo.so', 'libsclo.so', 'libsdlo.so'):
        return objects
    if not P(runs).is_absolute() or not P(runs).is_file() or P(objects[0]).name != 'crti.o':
        raise ValueError('Expected absolute SPARC initializer object and crti first')
    return [objects[0], runs, *objects[1:]]


def link(n, output=None, *, omit=(), soname=None, replay=None):
    info=sp.check_output(['readelf','-d',old/n],text=True)
    libs=[o/'libx251.so'] if n=='libvclplug_genlo.so' else []
    fallback=[]
    for name in re.findall(r'\(NEEDED\).*?\[(.*?)\]',info):
        if name in omit:
            continue
        # The native CDE object list omits the extension gallery's JSON reader.
        # Keep the ordinary upstream UI's Orcus linkage intact.
        if n=='libcuilo.so' and liblists[n]==m/'libcuilo.native' and name.startswith('liborcus'):
            continue
        if name in ('libgcc_s.so.1','libstdc++.so.6','libsolcompat.so.1'): continue
        if name in core or (o/name).exists(): libs.append(o/name)
        elif (old/name).exists():
            fallback.append(name)
            libs.append(old/name)
        elif name.startswith('libX'):
            libs.extend(d/name for d in dirs if (d/name).exists())
    if n=='libutllo.so': libs.append('-lintl')
    selected=archives if n!='libspelllo.so' else [p for p in archives if 'UnpackedTarball' not in str(p) or 'hunspell' in str(p)]
    if fallback and os.environ.get('STRICT'): raise RuntimeError((n,fallback))
    dest=root/'stream16' if n=='libcomphelper.so' and os.environ.get('SST251_STREAM')=='16' else o
    if n=='libi18nlangtag.so' and os.environ.get('SST251_TAG')=='1': dest=root/'tags'
    if output is not None: dest=output
    dest.mkdir(exist_ok=True)
    target=dest/(n+'.tmp')
    a,b=start_for(n, start),end
    kind=['-shared','-Wl,-soname,'+(soname or n)]
    if n=='soffice.bin':
        if os.getenv('SST251_ADVICE')=='1':
            dest=root/'advice'
            dest.mkdir(exist_ok=True)
            target=dest/(n+'.tmp')
        libs=[o/'libuno_sal.so.3']
        kind=['-Wl,--wrap=main,--wrap=soffice_main']
        a=[crt('crt1'),crt('crti'),crt('crtbegin'),entry]
        b=[crt('crtend'),crt('crtn')]
    elif local_calls:
        kind.append('-Wl,-Bsymbolic-functions')
    provisional=['-Wl,--allow-shlib-undefined'] if not os.environ.get('STRICT') else []
    runtime=os.getenv('SST251_SHARED_UNWIND')
    link_deps=deps
    if runtime and n!='soffice.bin':
        provider=P(runtime)
        if not provider.is_absolute() or provider.name!='libstdc++.so.6' or not provider.is_file():
            raise ValueError(runtime)
        if '[libstdc++.so.6]' in info:
            kind.append('-Wl,--wrap=_Unwind_Resume')
            link_deps=list(deps)
            runtime_slots=[i for i,dep in enumerate(deps) if P(dep).name==provider.name]
            if len(runtime_slots)!=1:
                raise ValueError(('expected one private C++ runtime',deps))
            link_deps[runtime_slots[0]]=provider
    cmd=[*flags,*provisional,*kind,*a,'@'+str(liblists[n]),*libs,'-Wl,--start-group',*selected,'-Wl,--end-group',*link_deps,*b,'-o',target]
    with (logs/n).open('w') as f:
        print('provisional',*fallback,file=f,flush=True)
        if sp.call(cmd,stderr=f,stdout=f): return n
    if replay is not None:
        replay(soname or n, cmd)
    target.replace(dest/n)
if __name__=='__main__':
    advice=os.getenv('SST251_ADVICE')=='1'
    entry=root/('advice.o' if advice else 'entry.o')
    opts=['-DSST251_ADVICE','-nostdinc','-isystem',sp.check_output([cc,'-print-file-name=include'],text=True).strip(),'-isystem',u/'include'] if advice else []
    sp.run([cc,'-mcpu=v7',*opts,'-c',m/'entry251.c','-o',entry],check=True)
    with ThreadPoolExecutor(3) as pool:
        names=sys.argv[1:] or sorted(liblists)
        failed=list(filter(None,pool.map(link,names)))
        print(len(names)-len(failed),'linked of',len(names),'failed:',*failed)
        sys.exit(bool(failed))
