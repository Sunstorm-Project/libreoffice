"""Private paired builds of document or service libraries with optional read hints."""
import os
os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
import desktop251 as d
sp=d.sp
services=os.getenv('SERVICE_ADVICE251')=='1'
stem='service-advice' if services else 'module-advice'
pool=os.getenv('CONFIG_POOL251')=='1'
lazy=os.getenv('LAZY_UI251')=='1'
if pool or lazy:
    assert services
    stem='lazy-ui' if lazy else 'config-pool'
if os.getenv('OPTIONAL251')=='1':
    assert lazy
    stem='optional-probe' if os.getenv('OPTIONAL_PROBE251')=='1' else 'optional'
if os.getenv('COMPACT251')=='1':
    assert stem=='optional'
    stem='lean-config' if os.getenv('LEAN_CONFIG251')=='1' else 'compact'
if os.getenv('KEYS251')=='1':
    assert stem=='lean-config'
    stem='keys-demand'
copy8=os.getenv('COPY8251')=='1'
if copy8:
    assert services and not pool and not lazy
    stem='copy8-'
    if os.getenv('NATIVE_WARNING251')=='1':
        stem='warning-test' if os.getenv('WARNING_PROBE251')=='1' else 'warning-gen'
info_plugin=os.getenv('INFO_PLUGIN251')=='1'
info_writer=os.getenv('INFO_WRITER251')=='1'
if info_plugin:
    assert copy8 and stem=='warning-gen'
    stem='dialog-plugin' if os.getenv('DIALOG_PLUGIN251')=='1' else 'info-plugin'
if os.getenv('SELECTION_STOP251')=='1':
    assert stem=='dialog-plugin'
    stem='selection-stop'
if info_writer:
    assert not services
    stem='info'
pages=os.getenv('PAGES251')=='1'
if pages:
    assert not services
    stem='preview-demand' if os.getenv('PREVIEW_DEMAND251')=='1' else 'pages'
formula=os.getenv('FORMULA_DEMAND251')=='1'
if formula:
    assert stem=='module-advice'
    stem='growth' if os.getenv('GROWTH251')=='1' else 'formula-demand'
if os.getenv('HEADER251')=='1':
    assert formula
    stem='header'
if os.getenv('FILL251')=='1':
    assert stem=='dialog-plugin'
    stem='fill'
out=d.root/stem
out.mkdir(exist_ok=True)
obj=out/'hint.o'
sp.run([d.cc,'-mcpu=v7','-Os','-fPIC','-Wall','-Werror','-nostdinc','-isystem',
        sp.check_output([d.cc,'-print-file-name=include'],text=True).strip(),
        '-isystem',d.u/'include','-c',d.m/'module-advice251.c','-o',obj],check=True)
d.start=[*d.start,obj]
def abi(p):
    syms=sp.check_output(['readelf','--dyn-syms','-W',p],text=True)
    deps=sp.check_output(['readelf','-d',p],text=True)
    return ({(v[7],v[3],v[4]) for line in syms.splitlines() if len(v:=line.split())>=8 and v[6]!='UND' and v[4] in ('WEAK','GLOBAL')},
            [l.strip() for l in deps.splitlines() if '(NEEDED)' in l])
names=['libswlo.so','libsclo.so','libsdlo.so']
baseline=d.o
if services:
    names=['libconfigmgrlo.so','libpackage2.so','libucpfile1.so',
           'libfilterconfiglo.so','libi18npoollo.so','libvclplug_genlo.so']
    baseline=out/'baseline'
    baseline.mkdir(exist_ok=True)
    sp.run(['tar','xf',d.m/'native-ordered251.tar','-C',baseline,
            *('./'+n for n in names)],check=True)
if pool or lazy:
    names=['libconfigmgrlo.so']
    exports=out/'config.exports'
    symbols=sorted(sym for sym,_,_ in abi(baseline/names[0])[0])
    exports.write_text('{ global: '+'; '.join(symbols)+'; local: *; };')
    d.flags=[*d.flags,'-Wl,--version-script='+str(exports)]
    d.liblists[names[0]]=d.m/(stem+'251.list')
if copy8: names=['libvclplug_genlo.so']
if pages:
    names=['libsdlo.so']
    d.liblists[names[0]]=d.m/(stem+'251.list')
    if stem=='preview-demand':
        # Keep the disk store's shared_ptr support internal to Draw.
        script=out/'preview.map'
        script.write_text('{ local: _ZTVSt16_Sp_counted_baseILN9__gnu_cxx12_Lock_policyE1EE; };')
        d.flags=[*d.flags,'-Wl,--version-script='+str(script)]
if info_writer:
    names=['libswlo.so']
    d.liblists[names[0]]=d.m/'info251.list'
    # The size-optimized object instantiates one extra internal std::list helper.
    script=out/'writer.map'
    script.write_text('{ local: _ZNSt7__cxx1110_List_baseIP10SdrTextObjSaIS2_EE8_M_clearEv; };')
    d.flags=[*d.flags,'-Wl,--version-script='+str(script)]
if formula:
    names=['libsclo.so']
    d.liblists[names[0]]=d.m/('header251.list' if stem=='header' else 'formula-demand251.list')
    # Recompiling global.cxx emits one new weak std::set<char16_t> helper.
    script=out/'calc.map'
    script.write_text('{ local: _ZNSt8_Rb_treeIDsDsSt9_IdentityIDsESt4lessIDsESaIDsEE16_M_insert_uniqueIDsEESt4pairISt17_Rb_tree_iteratorIDsEbEOT_; };')
    d.flags=[*d.flags,'-Wl,--version-script='+str(script)]
for name in names:
    if name=='libvclplug_genlo.so':
        d.liblists[name]=d.m/(stem+'251.list' if copy8 else 'native-gen.list')
        d.deps[:0]=['/opt/sysroot-build/usr/dt/lib/libXm.so.3','-lXt','-lX11']
    if d.link(name,out): raise RuntimeError((d.logs/name).read_text()[-600:])
    if stem in ('growth','header'):
        sp.run(['cp',out/name,out/'calc-unstripped.so'],check=True)
    sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/name],check=True)
    expected=abi(baseline/name)
    if info_plugin:
        expected[0].add(('sst251_information','FUNC','GLOBAL'))
        if stem in ('dialog-plugin','selection-stop','fill'):
            expected[0].add(('sst251_begin_form_v2','FUNC','GLOBAL'))
            expected[0].add(('sst251_form_v2','FUNC','GLOBAL'))
            expected[0].add(('sst251_prompt','FUNC','GLOBAL'))
            expected[0].add(('sst251_begin_prompt','FUNC','GLOBAL'))
            expected[0].add(('sst251_spin_v1','FUNC','GLOBAL'))
    assert abi(out/name)==expected,name
    print(name,(out/name).stat().st_size,flush=True)
sp.run(['tar','cf',d.m/(stem+'251.tar'),'-C',out,*names],check=True)
