"""Private partial merge using the upstream merge list and already loaded libraries."""
import os
import sys
os.environ.update(SST251_STREAM='16',SST251_LOCAL_CALLS='1')
from desktop251 import *
private=os.environ.get('SST251_HIDE')=='1'
depth8=os.environ.get('SST251_DEPTH8')=='1'
if depth8:
    assert private
    liblists['libvcllo.so']=m/'depth8.list'
out=root/('depth8' if depth8 else 'hidden' if private else 'merge')
if os.getenv('SST251_MAP'):
    assert private and not depth8
    out=root/'profiled'
ordered=os.getenv('SST251_ORDER')=='1'
if ordered:
    assert private and not depth8 and not os.getenv('SST251_MAP')
    out=root/'ordered'
native=os.getenv('SST251_NATIVE')=='1'
if native:
    assert not depth8 and not os.getenv('SST251_MAP')
    out=root/('native-ordered' if ordered else 'native-hidden' if private else 'native')
    for lib in ('libvcllo','libfwklo','libsfxlo','libsvtlo'):
        liblists[lib+'.so']=m/(lib+'.native')
types=os.getenv('SST251_PRIVATE_TYPES')=='1'
if types:
    assert native and private and ordered
    out=root/'native-types'
text_read=os.getenv('TEXT_READ251')=='1'
if text_read:
    assert native and ordered and not types
    out=root/'text-read'
    liblists['libvcllo.so']=m/'text-read251.list'
commands=os.getenv('COMMAND_CACHE251')=='1'
if commands:
    assert text_read
    out=root/'commands'
    liblists['libfwklo.so']=m/'command-cache251.list'
direct=os.getenv("DIRECT251")=='1'
if direct:
    assert commands
    out=root/'direct'
    liblists['libfwklo.so']=m/'direct251.list'
defer_menu=os.getenv("DEFER_MENU251")=='1'
if defer_menu:
    assert commands
    out=root/'defer-menu'
    liblists['libfwklo.so']=m/'defer-menu251.list'
locality=os.getenv('LOCALITY251')=='1'
if locality:
    assert text_read
    out=root/'locality'
gc251=os.getenv('GC251')=='1'
if gc251:
    assert commands and not defer_menu and not locality
    out=root/'gc251'
sections251=os.getenv('SECTIONS251')=='1'
if sections251:
    assert gc251
    out=root/'sections251'
    liblists['libvcllo.so']=out/'vcl.list'
lingu251=os.getenv('LINGU_DEMAND251')=='1'
if lingu251:
    assert commands and not any((direct,defer_menu,locality,gc251))
    out=root/'lingu-demand'
    liblists['liblnglo.so']=m/'lingu-demand/objects.list'
dialog251=os.getenv('DIALOG251')=='1'
if dialog251:
    assert lingu251 and text_read
    out=root/'dialog251'
    liblists['libvcllo.so']=m/'dialog251.list'
motifbuilder=os.getenv('MOTIF_BUILDER251')=='1'
if motifbuilder:
    assert dialog251 and os.getenv('EDIT_ORDER251')!='1'
    out=root/'motif-builder251'
    liblists['libvcllo.so']=m/'motif-builder251.list'
month251=os.getenv('MONTH251')=='1'
if month251:
    assert motifbuilder
    out=root/'month251'
    oldscan='/tmp/check/workdir/CxxObject/svl/source/numbers/zforfind.o'
    scanlist=liblists['libsvllo.so'].read_text()
    assert scanlist.count(oldscan)==1
    liblists['libsvllo.so']=m/'month251.list'
    liblists['libsvllo.so'].write_text(scanlist.replace(oldscan,str(m/'month251.o')))
face251=os.getenv('FACE251')=='1'
if face251:
    assert month251
    out=root/'face251'
    oldwall='/tmp/check/workdir/CxxObject/vcl/source/outdev/wallpaper.o'
    walllist=liblists['libvcllo.so'].read_text()
    assert walllist.count(oldwall)==1
    liblists['libvcllo.so']=m/'face251.list'
    liblists['libvcllo.so'].write_text(walllist.replace(oldwall,str(m/'face251.o')))
stock251=os.getenv('STOCK251')=='1'
builderobj='stock251.o' if stock251 else 'motif-builder251.o'
if stock251:
    assert face251
    out=root/'stock251'
    objlist=liblists['libvcllo.so'].read_text()
    assert objlist.count('motif-builder251.o')==1
    liblists['libvcllo.so']=m/'stock251.list'
    liblists['libvcllo.so'].write_text(objlist.replace('motif-builder251.o',builderobj))
localtypes=os.getenv('WELD_LOCAL_TYPES251')=='1'
if localtypes:
    assert motifbuilder and os.getenv('EDIT_ORDER251')!='1'
    out=root/'weld-local-types251'
editorder=os.getenv('EDIT_ORDER251')=='1'
if editorder:
    assert dialog251
    out=root/'edit-order251'
out.mkdir(exist_ok=True)
def needed(f):
    return re.findall(r'NEEDED.*?\[(.*?)\]',sp.check_output(['readelf','-d',f],text=True))
src=P('/src/solenv/gbuild/extensions/pre_MergedLibsList.mk').read_text()
eligible=set(re.findall(r'^\s*([a-z0-9_]+)\s+\\',src,re.M))
names={f'lib{x}{suffix}.so' for x in eligible for suffix in ('lo','')}
main='libsofficeapp.so'
members=[]
other=[]
def add(n):
    if n in members or n in other:return
    if n not in names or n not in liblists:
        other.append(n)
        return
    members.append(n)
    for dep in needed(o/n):add(dep)
add(main)
assert len(members)>12
if lingu251: assert 'liblnglo.so' in members
print(len(members),*members,flush=True)
outside=[]
for n in other:
    if (o/n).exists():outside.append(o/n)
    else:
        p=next(d/n for d in dirs if (d/n).exists())
        outside.append(p)
print('external',*[p.name for p in outside],flush=True)
assert not any(set(needed(p))&set(members) for p in outside)
if native:
    png_index, = [i for i, path in enumerate(archives) if path.name == 'liblibpng.a']
    archives[png_index] = m/'libpngread251.a'
    if str(m/'PngImageWriter251.o') not in liblists['libvcllo.so'].read_text().split():
        raise RuntimeError('Regenerate native lists with the scoped PNG adapter')
cmd=[*flags,'-shared','-Wl,-Bsymbolic-functions,-soname,'+main,*start_for(main, start),
     *['@'+str(liblists[n]) for n in members],*outside,'-Wl,--start-group',*archives,'-Wl,--end-group',*deps,*end,'-o',out/main]
version=root/'merge/private.map'
order=root/'profiled/order.ld'
if native and private:
    rows=sp.check_output(['readelf','-W','--dyn-syms',m/'native-gen.so'],text=True).splitlines()
    refs={v[7].split('@')[0] for line in rows if len(v:=line.split())>=8 and v[6]=='UND'}
    lines=version.read_text().splitlines()
    keep=[line for line in lines if line.strip().rstrip(';') not in refs]
    print('restored native plugin exports',len(lines)-len(keep),flush=True)
    if types or localtypes:
        extra=(m/('weld-local-types251.list' if localtypes else 'private-data251.list')).read_text().splitlines()
        assert keep[-1]=='};' and all(re.fullmatch('_ZT[ISVT][a-zA-Z0-9_]+',n) for n in extra)
        assert not (refs & set(extra))
        keep[-1:-1]=['  '+n+';' for n in extra]
    if dialog251:
        # The active Weld implementation emits additional weak weld vtables.
        # Keep exactly the previously published ones visible.
        def weld_tables(path, options):
            rows=sp.check_output(['sparc-sun-solaris2.7-nm',*options,path],text=True)
            return {row.split()[-1] for row in rows.splitlines()
                    if re.search(r' V _ZT[TV]N4weld[a-zA-Z0-9_]+$',row)}
        internal=weld_tables(m/builderobj if motifbuilder else m/'message-weld251.o',[])-weld_tables(m/'lingu-demand251.so',['-D'])
        assert keep[-1]=='};' and not (internal & refs)
        keep[-1:-1]=['  '+n+';' for n in sorted(internal)]
    if motifbuilder:
        # The private Motif UNO adapters are instantiated in the builder only.
        # Preserve existing public types and reject any external references.
        def local_adapter_tables(path, options):
            rows=sp.check_output(['sparc-sun-solaris2.7-nm',*options,path],text=True)
            return {row.split()[-1] for row in rows.splitlines()
                if re.search(r' V _ZT[ISV]N4cppu14WeakImplHelperIJN3com3sun4star(?:3awt7XWindowENS4_26XSystemDependentWindowPeer|12datatransfer3dnd19XDragSourceListener)EEEE$',row)}
        local_adapter=local_adapter_tables(m/builderobj,[])-local_adapter_tables(m/'dialog251.so',['-D'])
        assert keep[-1]=='};' and not (local_adapter & refs)
        keep[-1:-1]=['  '+n+';' for n in sorted(local_adapter)]
        # Keep new weak std::map internals local without hiding existing exports.
        def map_helpers(path, options):
            rows=sp.check_output(['sparc-sun-solaris2.7-nm',*options,path],text=True)
            return {row.split()[-1] for row in rows.splitlines()
                    if re.search(r' W _ZNSt8_Rb_tree[a-zA-Z0-9_]+$',row)}
        extra=map_helpers(m/builderobj,[])-map_helpers(m/'dialog251.so',['-D'])
        assert keep[-1]=='};' and not (extra & refs)
        keep[-1:-1]=['  '+n+';' for n in sorted(extra)]
    version=out/'private.map'
    version.write_text('\n'.join(keep)+'\n')
    if ordered:
        layout=order.read_text()
        for folder,name in [('vcl/source/filter/png','PngImageWriter'),('vcl/source/image','ImplImageTree'),('vcl/source/window','menu'),('vcl/source/window','menubarwindow'),('vcl/source/window','brdwin'),('vcl/source/window','status'),('vcl/source/control','scrbar'),('framework/source/layoutmanager','toolbarlayoutmanager'),('framework/source/uielement','menubarmanager'),('framework/source/dispatch','closedispatcher'),('sfx2/source/sidebar','Theme'),('vcl/source/app','settings'),('vcl/source/app','themecolors'),('svtools/source/config','colorcfg')]:
            oldobj='/tmp/check/workdir/CxxObject/'+folder+'/'+name+'.o(.text)'
            assert layout.count(oldobj)==1
            layout=layout.replace(oldobj,str(m/(name+'251.o'))+'(.text)')
        if commands:
            layout=layout.replace('/tmp/check/workdir/CxxObject/framework/source/uielement/uicommanddescription.o(.text)',str(m/'command-cache251.o')+'(.text)')
        if direct:
            layout=layout.replace('/out/media251/command-cache251.o(.text)','/out/media251/direct251.o(.text)')
        if defer_menu:
            layout=layout.replace('/out/media251/menubarmanager251.o(.text)','/out/media251/defer-menu251.o(.text)')
        if text_read:
            layout=layout.replace('/tmp/check/workdir/CxxObject/vcl/unx/generic/gdi/cairotextrender.o(.text)',str(m/'text-read251.o')+'(.text)')
        if motifbuilder:
            layout=layout.replace('/tmp/check/workdir/CxxObject/vcl/source/window/dialog.o(.text)',str(m/'strict-dialog251.o')+'(.text)')
        elif dialog251:
            for unit,name in [('window/layout','message-layout251'),('app/salvtables','message-weld251')]:
                layout=layout.replace('/tmp/check/workdir/CxxObject/vcl/source/'+unit+'.o(.text)',str(m/(name+'.o'))+'(.text)')
            layout=layout.replace('/tmp/check/workdir/CxxObject/vcl/source/window/dialog.o(.text)',str(m/'dialog251.o')+'(.text)')
        if face251:
            layout=layout.replace(oldwall+'(.text)',str(m/'face251.o')+'(.text)')
        if month251:
            layout=layout.replace(oldscan+'(.text)',str(m/'month251.o')+'(.text)')
        if motifbuilder:
            layout=layout.replace('/tmp/check/workdir/CxxObject/vcl/source/app/salinst.o(.text)',str(m/builderobj)+'(.text)')
        if lingu251:
            for unit in ('lngsvcmgr','spelldsp','hyphdsp'):
                layout=layout.replace('/tmp/check/workdir/CxxObject/linguistic/source/'+unit+'.o(.text)',str(m/'lingu-demand'/unit)+'.o(.text)')
        if sections251:
            for pair in (out/'order.tsv').read_text().splitlines():
                old,new=pair.split()
                layout=layout.replace(old+'(.text)',new+'(.text .text.*)')
        order=out/'order.ld' 
        if editorder:
            layout=(m/'edit-order251.ld').read_text()
        order.write_text((m/'locality251.ld').read_text() if locality else layout)
if gc251:cmd.insert(1,'-Wl,--gc-sections')
if private:cmd.insert(1,'-Wl,--version-script='+str(version))
if os.getenv('SST251_MAP'):cmd.insert(1,'-Wl,-Map='+str(out/'text.map'))
if ordered and native:
    # Precomputed locality and edit orders can still name the original.
    old_png='/tmp/check/workdir/CxxObject/vcl/source/filter/png/PngImageWriter.o('
    final_layout=order.read_text().replace(old_png,str(m/'PngImageWriter251.o')+'(')
    order=out/'png-order.ld'
    order.write_text(final_layout)
if ordered:cmd.insert(1,'-Wl,--section-ordering-file='+str(order)+',-Map='+str(out/'layout.map'))
sp.run(cmd,check=True)
if native:
    sp.run([sys.executable,m/'check-png-link251.py',out/main,m/'libsstpngwrite.so'],check=True)
if os.getenv('SST251_MAP'):
    sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',out/'check.so',out/main],check=True)
    sp.run(['cmp',out/'check.so',m/'trace-source.so'],check=True)
    sys.exit(0)
(out/'members').write_text('\n'.join(members)+'\n')
# Keep the existing filenames for registry and plugin users. The real
# definitions live in the main dependency, including UNO entry points.
for name in members[1:]:
    sp.run([*flags,'-shared','-Wl,-soname,'+name,'-Wl,--no-as-needed',out/main,'-o',out/name],check=True)
    assert needed(out/name)==[main]
