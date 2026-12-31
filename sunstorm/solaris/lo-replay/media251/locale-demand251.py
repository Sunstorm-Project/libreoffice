# SPDX-License-Identifier: MPL-2.0
"""Give every generated locale one owner and link its exact inherited data."""
from pathlib import Path
import re
import runpy
import subprocess

here = Path(__file__).resolve().parent
pool = 'libi18npoollo.so'
english = 'liblocaledata_en.so'
small = 'libsstlocaleus.so'
british = 'libsstlocalegb.so'
irish = 'libsstlocaleie.so'
regional = 'libsstlocaleregion.so'
# These groups have distinct consumers outside the English collection.
special = {small:('en_US',), british:('en_GB',), irish:('en_IE',),
           regional:('en_AU','en_NA','en_ZA')}
spanish, euro, others = ('liblocaledata_'+x+'.so' for x in ('es','euro','others'))
stock = (english,spanish,euro,others)
providers = (*special,*stock)
counts = dict(zip(stock,(24,22,95,144)))
stem = 'i18npool/source/localedata/localedata'
record = re.compile(r'\{\s*"([a-zA-Z0-9_]+)",\s*DataLocaleLibrary::(\w+)\s*\}')
audit = runpy.run_path(str(here/'check-program251.py'))
Image, require = audit['Image'], audit['require']


def owner(group, name):
    if group==english:
        for key,locales in special.items():
            if name in locales:
                return key
    return group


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
    # Keep the strings of each subprovider contiguous. The cache holds
    # static names from this array even when the caller changes its copy.
    offsets = {}
    offset = 0
    groups = []
    for lib,locales in special.items():
        for name in locales:
            require(dict(rows).get(name)=='EN',name)
            offsets[name] = offset
            text.append(f'    "{name}\\0"')
            offset += len(name)+1
        groups.append((lib,offset))
    slots = [0]*512
    for i,(name,kind) in enumerate(rows):
        h = len(name)
        for c in name:
            h = (h*33 + ord(c)) & 511
        while slots[h]:
            h = (h+1) & 511
        slots[h] = i+1
        if name not in offsets:
            offsets[name] = offset
            text.append(f'    "{name}\\0"')
            offset += len(name)+1
        items.append(f'    {{ {offsets[name]}, static_cast<sal_uInt16>(DataLocaleLibrary::{kind}) }},')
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
    text.extend(['static unsigned part251(const char* name)',
                 '{', '    const auto offset = name - names251;',
                 *[f'    if (offset < {end}) return {i};'
                   for i,(_,end) in enumerate(groups,1)],
                 '    return 0;', '}',
                 'static const char* module251(unsigned part, DataLocaleLibrary group)',
                 '{', '    switch (part) {',
                 *[f'        case {i}: return "{lib}";'
                   for i,(lib,_) in enumerate(groups,1)],
                 '        default: return getLibraryName(group);', '    }', '}'])
    code = source[:first]+'\n'.join(text)+source[last:]
    require(code.count('i.pLocale')==5,'review locale users')
    code = code.replace('i.pLocale','i.name()')
    # maLookupTable retains the original module key. Only the caller's
    # optional copy gets its localeName changed on a cache hit.
    for old,new in [
        ('            {\n                std::unique_lock aGuard( maMutex );\n                for (LocaleDataLookupTableItem',
         '''            const unsigned part = part251(i.name());
            {
                std::unique_lock aGuard( maMutex );
                for (LocaleDataLookupTableItem'''),
        ('if (rCurrent.dllName == i.pLib)',
         'if (rCurrent.dllName == i.pLib && part251(rCurrent.localeName) == part)'),
        ('getLibraryName(i.pLib)','module251(part, i.pLib)')]:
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
    queries = runpy.run_path(str(here/'locale-queries251.py'))
    numeric = runpy.run_path(str(here/'number-formats251.py'))
    boundaries = runpy.run_path(str(here/'break-key251.py'))
    units = {**queries['units'],numeric['mapper']:numeric['formats'],
             boundaries['stem']:boundaries['transform']}
    header = 'numberformatcode.hxx'
    (dest/header).write_text(numeric['header']((src/'i18npool/inc'/header).read_text()))
    table = objects['recipes']({stem,*units},src,work,dest/'commands',['i18npool'])
    baseline = work/'workdir/CxxObject'/(stem+'.o')
    prior = (locale/'main.list').read_text().split()
    old, = [Path(x) for x in prior if Path(x).name=='localedata.o']
    changed = dest/'localedata.cxx'
    changed.write_text(queries['getters'](adapt((src/(stem+'.cxx')).read_text())))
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
    replacements = {str(old):str(public)}
    for key,transform in units.items():
        original, = [item for item in prior if item.endswith('/'+key+'.o')]
        file = Path(key).name+'.cxx'
        (dest/file).write_text(transform((src/(key+'.cxx')).read_text()))
        for trial in (False,True):
            obj = dest/(Path(key).name+('.o' if trial else '.stock.o'))
            unit = (key,file if trial else '', 'speed')
            subprocess.run(objects['gbuild_unit'](table,src,dest,dest,unit,obj),check=True)
            if not trial:
                subprocess.run(['cmp',original,obj],check=True)
        replacements[original] = str(obj)
    result = dest/'main.list'
    result.write_text('\n'.join(replacements.get(x,x) for x in prior)+'\n')
    return result


def partition(objects):
    parts = {name:[] for name in providers}
    seen = set()
    for group,files in objects.items():
        require(len(files)==counts[group],('review locale objects',group))
        for path in files:
            tag = Path(path).stem.removeprefix('localedata_')
            require(tag!=Path(path).stem and tag not in seen,('locale object',path))
            seen.add(tag)
            parts[owner(group,tag)].append(path)
    # ti_ET is generated but absent from the dispatch list. Keep its API.
    require('ti_ET' in seen and len(seen)==285 and all(len(parts[k])==len(tags) for k,tags in special.items()),
            'incomplete locale partition')
    return parts


def link(desk, folder, shared):
    objects = {k:Path(desk.liblists[k]).read_text().split() for k in stock}
    parts = partition(objects)
    # Resolve references from the actual generated object files. Require
    # an earlier provider for every cross-library call. No runtime discovery.
    symbols = {}
    # The generated data getters use only the CRT and stack protection
    # outside the inheritance graph. Keep the generic linker's flags local.
    desk.flags = [*desk.flags,'-Wl,--as-needed,-rpath-link,'+str(shared)]
    target = folder/'providers'
    target.mkdir()
    for name,files in parts.items():
        original = name if name in stock else english
        lines = subprocess.check_output(['sparc-sun-solaris2.7-nm','-g',*files],text=True)
        defs,refs = set(),set()
        for row in lines.splitlines():
            fields = row.split()
            if len(fields)>=2 and fields[-1].startswith('get') and '_' in fields[-1]:
                (refs if fields[-2]=='U' else defs).add(fields[-1])
        require(defs and not defs.intersection(symbols),('duplicate locale ownership',name))
        symbols.update(dict.fromkeys(defs,name))
        require(refs<=symbols.keys(),('unresolved locale inheritance',refs-symbols.keys()))
        deps = sorted({symbols[k] for k in refs-defs})
        objlist = folder/(name+'.list')
        objlist.write_text(''.join(str(x)+'\n' for x in [*files,*(shared/d for d in deps)]))
        desk.liblists[original] = objlist
        if desk.link(original,target,soname=name,omit={english}):
            raise RuntimeError((desk.logs/original).read_text()[-1500:])
        subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',
                        shared/name,target/original],check=True)
        require(Image(shared/name).needed.intersection(providers)==set(deps),name)


def getters(image):
    return {k for k in image.defs if k.startswith('get')}


def expected(images):
    result = {k:set() for k in providers}
    for group in stock:
        for symbol in getters(images[group]):
            result[owner(group,symbol.split('_',1)[1])].add(symbol)
    require(len(result[small])==19 and sum(map(len,result.values()))==5134,
            'review generated locale exports')
    return result


def check_links(images, required):
    owners = {symbol:k for k,entries in required.items() for symbol in entries}
    require(len(owners)==sum(map(len,required.values())),'ambiguous locale API')
    for name in providers:
        image = images[name]
        require(image.soname==name and getters(image)==required[name],('locale API',name))
        require(image.needed.difference(providers)<={'libsolcompat.so.1','libc.so.1'},
                ('unexpected locale runtime',name,image.needed))
        imports = {k for k in image.refs if k.startswith('get')}
        require(imports<=owners.keys(),('unknown locale references',name,imports-owners.keys()))
        direct = {owners[k] for k in imports}
        require(direct==image.needed.intersection(providers)
                and direct<=set(providers[:providers.index(name)]),('locale dependencies',name,direct))
    for name,deps in [(spanish,{small}), (euro,{small,british,irish}),
                      (others,{small,british,regional})]:
        require(images[name].needed.intersection(providers)==deps,('locale inheritance',name))


def select(selected,program,folder):
    # Derive the complete export contract from the unchanged input files.
    prior = {k:Image(selected[program/k]) for k in stock}
    required = expected(prior)
    for name in providers:
        path = folder/name
        require(path.is_file() and not path.is_symlink() and
                ((program/name in selected)==(name in stock)),name)
        selected[program/name] = path
    check_links({k:Image(selected[program/k]) for k in providers},required)
    return required


def verify(program,reference):
    images = {k:Image(program/k) for k in providers}
    check_links(images,reference)
    require(not Image(program/pool).needed.intersection(providers), 'eager locale provider')
    data = (program/pool).read_bytes()
    require(all(n.encode()+b'\0' in data for n in providers), 'locale dispatch')
    elf = runpy.run_path(str(here/'check-readonly-frames251.py'))['Elf']
    def count(name):
        return len(elf((program/name).read_bytes()).bytes('.rela.dyn'))//12
    require(count(small)<7159//2,'insufficient locale relocation reduction')
    for name in providers:
        require(not any(k in images[name].refs for k in ('dlopen','dlsym')),
                ('unexpected dynamic locale dependency', name))
    print('RELA entries by English provider',[(k,count(k)) for k in (*special,english)])
