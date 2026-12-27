# SPDX-License-Identifier: MPL-2.0
"""Separate the en_US request from the complete English locale plug-in."""
from pathlib import Path
import re
import runpy
import subprocess

here = Path(__file__).resolve().parent
pool = 'libi18npoollo.so'
english = 'liblocaledata_en.so'
small = 'libsstlocaleus.so'
stem = 'i18npool/source/localedata/localedata'
record = re.compile(r'\{\s*"([a-zA-Z0-9_]+)",\s*DataLocaleLibrary::(\w+)\s*\}')
audit = runpy.run_path(str(here/'check-program251.py'))
Image, require = audit['Image'], audit['require']


def adapt(source):
    first = source.index('constexpr struct {\n    const char* pLocale;')
    last = source.index('\n};',first)+3
    table = source[first:last]
    rows = record.findall(table)
    require(len(rows)==len(dict(rows))==284 and rows[0]==('en_US','EN')
            and table.count('DataLocaleLibrary::')==len(rows)
            and {kind for _,kind in rows}=={'EN','ES','EURO','OTHERS'},'review locale table')
    # A pointer per locale forces a loader write even for an unused entry.
    # Preserve iteration order and static spelling lifetime for cached names.
    text = ['constexpr char names251[] =']
    items = []
    offset = 0
    slots = [0]*512
    for i,(name,kind) in enumerate(rows):
        h = len(name)
        for c in name:
            h = (h*33 + ord(c)) & 511
        while slots[h]:
            h = (h+1) & 511
        slots[h] = i+1
        text.append(f'    "{name}\\0"')
        items.append(f'    {{ {offset}, static_cast<sal_uInt16>(DataLocaleLibrary::{kind}) }},')
        offset += len(name)+1
    text.extend(['    ;','static_assert(sizeof(names251) <= 65536);',
                 'constexpr struct {','    sal_uInt16 offset;',
                 '    sal_uInt16 provider;',
                 '    DataLocaleLibrary library() const { return static_cast<DataLocaleLibrary>(provider); }',
                 '    const char* name() const { return names251 + offset; }',
                 '} aLibTable[] = {',*items,'};'])
    text.extend(["constexpr sal_uInt16 index251[] = {",
                 *["    "+",".join(map(str,slots[i:i+16]))+"," for i in range(0,512,16)],
                 "};", """
static unsigned lookup251(const OUString& key)
{
    unsigned h = key.getLength();
    if (h > MAX_NAME251)
        return 0;
    for (sal_Int32 i = 0; i < key.getLength(); ++i)
        h = 33u*h + key[i];
    for (h &= 511; index251[h]; h = (h+1) & 511)
    {
        unsigned id = index251[h];
        if (key.equalsAscii(aLibTable[id-1].name()))
            return id;
    }
    return 0;
}""".replace("MAX_NAME251",str(max(map(len,dict(rows)))))])
    code = source[:first]+'\n'.join(text)+source[last:]
    require(code.count('i.pLocale')==5,'review locale users')
    code = code.replace('i.pLocale','i.name()')
    # maLookupTable retains the original module key. Only the caller's
    # optional copy gets its localeName changed on a cache hit.
    for old,new in [
        ('            {\n                std::unique_lock aGuard( maMutex );\n                for (LocaleDataLookupTableItem',
         '''            const bool us251 = i.offset == 0;
            {
                std::unique_lock aGuard( maMutex );
                for (LocaleDataLookupTableItem'''),
        ('if (rCurrent.dllName == i.pLib)',
         'if (rCurrent.dllName == i.pLib && (rCurrent.localeName == names251) == us251)'),
        ('getLibraryName(i.pLib)',f'us251 ? "{small}" : getLibraryName(i.pLib)')]:
        require(code.count(old)==1,old)
        code = code.replace(old,new)
    # The original loop selects the earliest table entry matching either
    # spelling. Language-only aliases can match an earlier row than the input.
    old = """    for (const auto & i : aLibTable)
    {
        if (localeName.equalsAscii(i.name()) ||
                (bFallback && aFallback.equalsAscii(i.name())))
        {"""
    require(code.count(old)==1,'review locale search')
    code = code.replace(old,"""    unsigned selected251 = lookup251(localeName);
    if (bFallback)
    {
        unsigned other251 = lookup251(aFallback);
        if (other251 && (!selected251 || other251 < selected251))
            selected251 = other251;
    }
    if (selected251)
    {
        const auto& i = aLibTable[selected251-1];
        {""")
    return code.replace('i.pLib','i.library()')


def prepare(locale, dest, desk):
    src,work = Path('/src'),Path('/tmp/check')
    dest.mkdir()
    objects = runpy.run_path(str(here/'desktop-objects251.py'))
    service = runpy.run_path(str(here/'locale-services251.py'))
    table = objects['recipes']({stem},src,work,dest/'commands',['i18npool'])
    baseline = work/'workdir/CxxObject'/(stem+'.o')
    prior = (locale/'main.list').read_text().split()
    old, = [Path(x) for x in prior if Path(x).name=='localedata.o']
    changed = dest/'localedata.cxx'
    changed.write_text(adapt((src/(stem+'.cxx')).read_text()))
    nm = 'sparc-sun-solaris2.7-nm'
    def defined(path):
        return {s.split()[-1] for s in subprocess.check_output(
            [nm,'-g','--defined-only',path],text=True).splitlines() if s.split()}
    # Reuse the exact calendar provider imports promoted by locale-services.
    moved = [p for p in map(Path,(locale/'impl.list').read_text().split())
             if p.stem in service['units']]
    require({p.stem for p in moved}==service['units'],'missing calendar units')
    imported = {s.split()[-1] for s in subprocess.check_output(
        [nm,'-g','-u',*moved],text=True).splitlines() if len(s.split())>=2}
    expose = imported & defined(baseline)
    for trial in (False,True):
        obj = dest/('candidate.o' if trial else 'stock.o')
        unit = (stem,changed.name if trial else '','speed')
        subprocess.run(objects['gbuild_unit'](table,src,dest,dest,unit,obj),check=True)
        if not trial:
            subprocess.run(['cmp',baseline,obj],check=True)
        public = obj.with_suffix('.public.o')
        service['expose'](obj,expose,public)
        if not trial:
            subprocess.run(['cmp',old,public],check=True)
    result = dest/'main.list'
    result.write_text('\n'.join(str(public) if x==str(old) else x for x in prior)+'\n')
    generated = Path(desk.liblists[english]).read_text().split()
    unit, = [x for x in generated if Path(x).name=='localedata_en_US.o']
    require(len(generated)==24 and Path(unit).is_file(),'review English object list')
    (dest/'us.list').write_text(unit+'\n')
    return result


def link(desk, folder, shared):
    desk.liblists[english] = folder/'us.list'
    if desk.link(english,folder,soname=small):
        raise RuntimeError((desk.logs/english).read_text()[-1500:])
    subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',
                    shared/small,folder/english],check=True)


def verify(program):
    all_en, us, loader = [Image(program/name) for name in (english,small,pool)]
    functions = {k for k in all_en.defs if k.endswith('_en_US')}
    require(len(functions)==19 and {k for k in us.defs if k.startswith('get')}==functions
            and us.soname==small and us.defs<=all_en.defs,'US locale API')
    require(not {english,small}.intersection(us.needed|all_en.needed|loader.needed)
            and us.needed<=all_en.needed and us.refs<=all_en.refs,'locale dependencies')
    data = (program/pool).read_bytes()
    require(all(n.encode()+b'\0' in data for n in (english,small)), 'locale dispatch')
    elf = runpy.run_path(str(here/'check-readonly-frames251.py'))['Elf']
    def count(name):
        return len(elf((program/name).read_bytes()).bytes('.rela.dyn'))//12
    require(count(small)<count(english)//2,'insufficient locale relocation reduction')
    print('English and US-only RELA entries',count(english),count(small))
