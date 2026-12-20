"""Solaris replay overlay for drawing, page, chart and spreadsheet ODF properties."""
from pathlib import Path
import re
import shlex
import subprocess
import sys

units = {
    'xmloff/source/draw/sdpropls': 3,
    'xmloff/source/chart/PropertyMaps': 1,
    'xmloff/source/style/PageMasterStyleMap': 2,
    'sc/source/filter/xml/xmlstyle': 7,
    'xmloff/source/style/xmlprmap': 0,
    'xmloff/source/style/prhdlfac': 0,
}


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('Review XML mapper: '+old)
    return text.replace(old, new)


def transform(unit, s):
    if units[unit]:
        s, count = re.subn(r'^(const XMLPropertyMapEntry|XMLPropertyMapEntry const) (\w+)\[\] =',
                           r'constinit \1 \2[] =', s, flags=re.M)
        if count != units[unit]:
            raise ValueError('Review property arrays in '+unit)
        return s
    if unit.endswith('/prhdlfac'):
        return replace(s, '''    const XMLPropertyHandler* pRet = nullptr;

    if( mpImpl->maHandlerCache.find( nType ) != mpImpl->maHandlerCache.end() )
        pRet = mpImpl->maHandlerCache.find( nType )->second;

    return pRet;''', '''    auto it = mpImpl->maHandlerCache.find(nType);
    return it == mpImpl->maHandlerCache.end() ? nullptr : it->second;''')
    s = replace(s, '#include <vector>', '#include <vector>\n#include <mutex>')
    s = replace(s, '    OUString                           sXMLAttributeName;\n', '')
    s = replace(s, '    const XMLPropertyHandler          *pHdl;', '''    xmloff::token::XMLTokenEnum        eName;
    // maHdlFactories keeps the original factory alive across mapper merges.
    const XMLPropertyHandlerFactory   *factory;''')
    s = replace(s, '    sXMLAttributeName( GetXMLToken(rMapEntry.meXMLName) ),\n', '')
    s = replace(s, '''    pHdl( rFactory->GetPropertyHandler( rMapEntry.mnType & MID_FLAG_MASK ) )
{
    assert(pHdl);
}''', '''    eName(rMapEntry.meXMLName),
    factory(rFactory.get())
{
    assert(factory);
}''')
    start = s.index('    const XMLPropertyMapEntry* pIter = pEntries;')
    end = s.index('\n}\n\nXMLPropertySetMapper::~', start)
    if s[start:end].count('maMapEntries.push_back') != 2:
        raise ValueError('Review export filtering')
    s = s[:start]+'''    auto keep = [bForExport](const XMLPropertyMapEntry& r) {
        return !bForExport || !r.mbImportOnly;
    };
    size_t count = 0;
    for (auto p = pEntries; !p->IsEnd(); ++p)
        count += keep(*p);
    mpImpl->maMapEntries.reserve(count);
    for (auto p = pEntries; !p->IsEnd(); ++p)
        if (keep(*p))
            mpImpl->maMapEntries.emplace_back(*p, rFactory);'''+s[end:]
    s = replace(s, 'return mpImpl->maMapEntries[nIndex].sXMLAttributeName;',
                'return GetXMLToken(mpImpl->maMapEntries[nIndex].eName);')
    s = replace(s, 'rStrName == rEntry.sXMLAttributeName',
                'xmloff::token::IsXMLToken(std::u16string_view(rStrName), rEntry.eName)', 2)
    s = replace(s, 'rEntry.sXMLAttributeName == sXMLName',
                'xmloff::token::IsXMLToken(sXMLName, rEntry.eName)')
    return replace(s, 'return mpImpl->maMapEntries[nIndex].pHdl;', '''// Merged mappers can share a factory. Serialize first insertion
    // and lookup in its existing type cache, including derived factories.
    static std::recursive_mutex mutex;
    std::lock_guard guard(mutex);
    const auto& entry = mpImpl->maMapEntries[nIndex];
    return entry.factory->GetPropertyHandler(entry.nType & MID_FLAG_MASK);''')


def build(base, commands):
    out = Path.cwd()
    logs = [p.read_text().splitlines() for p in commands]
    for listing, ordering, calc in [('inputs','order.ld',False),
                                    ('libsclo.so.list','libsclo.so.order',True)]:
        items = (base/listing).read_text().split()
        order = (base/ordering).read_text()
        for unit in units:
            if unit.startswith('sc/') != calc:
                continue
            old, = [x for x in items if x.endswith('/'+unit+'.o')]
            source = Path('/src')/(unit+'.cxx')
            line, = [s for log in logs for s in log if ' -c $S/'+unit+'.cxx ' in s]
            cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
            for k,v in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                        ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
                cmd = cmd.replace(k,v)
            args = shlex.split(cmd)
            if '-fPIC' not in args or set(args) & {'&&', '-MF', '-MD', '-MMD'}:
                raise ValueError('Review compile command')
            args.append('-ffunction-sections')
            # Calc's split control retained the final -O2 from gbuild.
            if not calc:
                args.append('-Os')
            new = out/(source.stem+'.o')
            control = out/(source.stem+'.control.o')
            args[args.index('-o')+1] = str(control)
            subprocess.run(args,cwd='/src',check=True)
            subprocess.run(['cmp',old,control],check=True)
            target = out/source.name
            target.write_text(transform(unit,source.read_text()))
            args[args.index(str(source))] = str(target)
            args[args.index('-o')+1] = str(new)
            subprocess.run(args+['-I'+str(source.parent)],cwd='/src',check=True)
            subprocess.run(['sparc-sun-solaris2.7-size',control,new],check=True)
            if old+'(' not in order:
                raise ValueError('Missing '+old)
            order = order.replace(old+'(',str(new)+'(')
            items[items.index(old)] = str(new)
        (out/ordering).write_text(order)
        (out/listing).write_text('\n'.join(items)+'\n')
    for name in ('desktop251.py','language-link251.py'):
        (out/name).write_bytes((base/name).read_bytes())


if __name__ == '__main__':
    build(Path(sys.argv[1]), list(map(Path,sys.argv[2:])))
