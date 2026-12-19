"""Isolate the ICU i18n service objects behind the existing UNO constructors."""
from pathlib import Path
import re
import struct
import subprocess
import sys

pool = 'libi18npoollo.so'
provider = 'libsstcalendar.so'
units = set('calendarImpl calendar_gregorian calendar_hijri calendar_jewish collator_unicode ordinalsuffix ignoreDiacritics_CTL'.split())
helpers = set('localedata dispatch transliteration_commonclass transliteration_Ignore nativenumbersupplier'.split())
ordinal = 'com_sun_star_i18n_OrdinalSuffix_get_implementation'


def sources(text):
    pattern = r'^IMPL_UNO_CONSTRUCTOR(?:_CTX)?\( (Calendar\w+|Collator_Unicode) \)$'
    names = re.findall(pattern, text, re.M)
    if len(set(names)) != 11 or len(names) != 11:
        raise ValueError(names)
    diac = 'IMPL_CREATEINSTANCE( ignoreDiacritics_CTL )'
    if text.count(diac) != 1:
        raise ValueError(diac)
    impl = text[:text.index('IMPL_CREATEINSTANCE( ignoreDiacritics_CTL )')]
    impl += '\n'.join(m[0] for m in re.finditer(pattern, text, re.M))
    impl += '''
extern "C" SAL_DLLPUBLIC_EXPORT css::uno::XInterface* sst_diacritic_v1(
    css::uno::XComponentContext*, css::uno::Sequence<css::uno::Any> const&)
{
    return cppu::acquire(new ignoreDiacritics_CTL());
}
'''
    api = '''
#include <osl/module.hxx>
#include <com/sun/star/uno/RuntimeException.hpp>
namespace {
void serviceAnchor251() {}
using Factory251 = css::uno::XInterface* (*)(css::uno::XComponentContext*,
                                              css::uno::Sequence<css::uno::Any> const&);
Factory251 loadFactory251(const char* name)
{
    osl::Module module;
    if (!module.loadRelative(serviceAnchor251, "libsstcalendar.so", SAL_LOADMODULE_NOW))
        throw css::uno::RuntimeException(u"Cannot load libsstcalendar.so"_ustr);
    auto factory = reinterpret_cast<Factory251>(module.getFunctionSymbol(OUString::createFromAscii(name)));
    if (!factory)
        throw css::uno::RuntimeException(u"Missing locale service "_ustr + OUString::createFromAscii(name));
    module.release();
    return factory;
}
}
'''
    for name in ['i18npool_'+n+'_get_implementation' for n in names]+[ordinal]:
        api += f'''
extern "C" SAL_DLLPUBLIC_EXPORT css::uno::XInterface* {name}(
    css::uno::XComponentContext* context, css::uno::Sequence<css::uno::Any> const& args)
{{
    static const auto create = loadFactory251("sst_{name}");
    return create(context, args);
}}
'''
    api += '''
static uno::Reference<uno::XInterface> ignoreDiacritics_CTL_CreateInstance(
    const uno::Reference<lang::XMultiServiceFactory>&)
{
    static const auto create = loadFactory251("sst_diacritic_v1");
    return uno::Reference<uno::XInterface>(create(nullptr, {}), SAL_NO_ACQUIRE);
}
'''
    return re.sub(pattern, '', text, flags=re.M).replace(diac,api), impl.replace('i18npool_##ImplName', 'sst_i18npool_##ImplName')


def expose(path, symbols, out):
    # Promote only the exact undefined imports of the separated objects.
    # The provider must reuse the pool's live locale state and data dispatch.
    data = bytearray(path.read_bytes())
    if data[:6] != b'\x7fELF\x01\x02' or data[16:20] != b'\0\1\0\2':
        raise ValueError(path)
    start, = struct.unpack_from('>I',data,32)
    width,count = struct.unpack_from('>HH',data,46)
    sections = list(struct.iter_unpack('>10I', data[start:start+width*count]))
    table, = [s for s in sections if s[1]==2]
    strings = sections[table[6]][4]
    found=set()
    for off in range(table[4],table[4]+table[5],16):
        idx,_,_,info,other,section = struct.unpack_from('>IIIBBH',data,off)
        if not section or info>>4 not in (1,2):
            continue
        name=data[strings+idx:data.index(0,strings+idx)].decode()
        if name in symbols:
            if other not in (0,2):
                raise ValueError(name)
            data[off+13]=0
            found.add(name)
    if found != symbols:
        raise ValueError(symbols-found)
    out.write_bytes(data)


def prepare(base):
    src=Path('/src/i18npool/source/registerservices/registerservices.cxx')
    main, impl=sources(src.read_text())
    Path('main.cxx').write_text(main)
    Path('impl.cxx').write_text(impl)
    objects=list(map(Path,(base/'pool.list').read_text().split()))
    if not (units|helpers|{'registerservices'}) <= {p.stem for p in objects}:
        raise ValueError(base)
    moved=[p for p in objects if p.stem in units]
    nm='sparc-sun-solaris2.7-nm'
    def names(args):
        return {l.split()[-1] for l in subprocess.check_output([nm,'-g',*args],text=True).splitlines() if len(l.split())>=2}
    imports=names(['-u',*moved])
    kept=[Path.cwd()/'main.o']
    for p in objects:
        if p.stem in units or p.stem=='registerservices':
            continue
        if p.stem in helpers:
            symbols=imports & names(['--defined-only',p])
            dest=Path.cwd()/p.name
            expose(p,symbols,dest)
            p=dest
        kept.append(p)
    old,=[p for p in moved if p.stem=='ordinalsuffix']
    dest=Path.cwd()/old.name
    subprocess.run(['sparc-sun-solaris2.7-objcopy','--redefine-sym',ordinal+'=sst_'+ordinal,old,dest],check=True)
    moved[moved.index(old)]=dest
    for label,items in [('main',kept),('impl',[Path.cwd()/'impl.o',*moved,Path.cwd()/'linked'/pool])]:
        Path(label+'.list').write_text(''.join(str(p)+'\n' for p in items))


if __name__=='__main__':
    prepare(Path(sys.argv[1]))


def stage_writer(program, merged):
    image = merged['Image']
    writer = program/'libswlo.so'
    icu = 'libicui18n.so.78'
    old = image(writer)
    shared = image(program/pool)
    extra = image(program/provider)
    if icu in shared.needed or provider in shared.needed or not {pool,icu} <= extra.needed:
        raise ValueError((shared.needed,extra.needed))
    factories = {n for n in shared.defs if re.fullmatch('i18npool_(Calendar.+|Collator_Unicode)_get_implementation',n)}
    expected = {'sst_'+n for n in factories|{ordinal}} | {'sst_diacritic_v1'}
    if len(factories)!=11 or ordinal not in shared.defs or not expected <= extra.defs:
        raise ValueError((factories,expected-extra.defs))
    if not {icu,pool} <= old.needed or (old.refs|old.weak_refs) & image(program/icu).defs:
        raise ValueError('Recheck direct Writer ICU i18n consumers')
    if writer.is_symlink() or writer.stat().st_nlink!=1:
        raise ValueError(writer)
    writer.write_bytes(merged['compact'](writer.read_bytes(),{icu},None))
    new = image(writer)
    if (new.refs,new.weak_refs,new.defs,new.needed)!=(old.refs,old.weak_refs,old.defs,old.needed-{icu}):
        raise ValueError('Unexpected Writer change')
