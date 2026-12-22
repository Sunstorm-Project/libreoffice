# SPDX-License-Identifier: MPL-2.0
"""Generate Calc discovery metadata from the bundled providers and their UNO IDL."""
from pathlib import Path
import re

services = {
    'Analysis': ('analysis', 'ANALYSIS', ['XAnalysis']),
    'DateFunctions': ('datefunc', 'DATE', ['XDateFunctions', 'XMiscFunctions']),
    'PricingFunctions': ('pricing', 'PRICING', ['XPricingFunctions']),
}
arg_types = {
    'long': 'INTEGER', 'double': 'DOUBLE', 'string': 'STRING',
    'any': 'VALUE_OR_ARRAY', 'sequence<any>': 'VARARGS',
    'com::sun::star::beans::XPropertySet': 'CALLER',
    **{'sequence<sequence<'+s+'>>': t+'_ARRAY'
       for s, t in [('long','INTEGER'), ('double','DOUBLE'), ('string','STRING')]},
}
categories = dict(DateTime='Date&Time', Finance='Financial', Math='Mathematical',
                  Inf='Information', Tech='Technical', Text='Text')


def check(cond, item):
    if not cond:
        raise ValueError(('review Calc add-in catalog', item))


def clean(path):
    return re.sub(r'/\*.*?\*/|//[^\n]*', '', path.read_text(), flags=re.S)


def methods(path):
    text = clean(path)
    body, = re.findall(r'\binterface\s+'+path.stem+r'\s*(?::[^{]*)?\{([^{}]*)\}', text, re.S)
    for declaration in body.split(';'):
        if not declaration.strip():
            continue
        match = re.fullmatch(r'\s*([\w:<> ]+?)\s+(\w+)\s*\((.*?)\)\s*(?:raises\s*\(.*\))?\s*',
                             declaration, re.S)
        check(match, (path.name, declaration))
        yield match.groups()


def slots(source):
    # Introspection lists inherited methods once, followed by declared methods
    # in XTypeProvider order. Rejected methods still consume function numbers.
    def count(names):
        total = 0
        for name in names:
            root = 'offapi' if name in ('XAddIn','XCompatibilityNames') else 'udkapi'
            path, = (source/root/'com/sun/star').glob('*/'+name+'.idl')
            total += len(list(methods(path)))
        return total
    return (count(['XInterface','XLocalizable','XAddIn','XCompatibilityNames']),
            count(['XServiceName','XServiceInfo','XTypeProvider','XWeak']),
            count(['XComponent']))


def functions(source, service):
    folder, prefix, interfaces = services[service]
    base = source/'scaddins'
    unit = base/'source'/folder
    header = clean(unit/(folder+'.hxx'))
    component = service == 'Analysis'
    kind = 'WeakComponentImplHelper' if component else 'WeakImplHelper'
    params, = re.findall(kind+r'\s*<([^>]+)>', header)
    check([s.strip().split('::')[-1] for s in params.split(',')] ==
          ['XAddIn','XCompatibilityNames',*interfaces,'XServiceName','XServiceInfo'], service)
    labels = dict(re.findall(r'#define\s+('+prefix+r'_FUNCNAME_\w+)\s+NC_\("\1",\s*"([A-Z0-9_\.]+)"\)',
                             clean(base/'inc/strings.hrc')))
    text = clean(unit/('analysishelper.cxx' if component else folder+'.cxx'))
    rows = {}
    compatibility = {}
    implementation = clean(unit/(folder+'.cxx'))
    for key, expected in [('pLang',['de','en']),('pCoun',['DE','US'])]:
        definition, = re.findall(key+r'\[\]\s*=\s*\{([^}]+)\}', implementation)
        check(re.findall(r'"(\w+)"', definition) == expected[int(folder == 'pricing'):], key)
    if folder != 'pricing':
        for name, body in re.findall(prefix+r'_DEFFUNCNAME_(\w+)\[2\]\s*=\s*\{([^}]+)\}',
                                     clean(unit/'deffuncname.hxx')):
            de, en = re.findall(r'"([\w.]+)"', body)
            compatibility['get'+name] = de, en
    if folder == 'pricing':
        for method, key, en, category in re.findall(
                r'\{\s*"(get\w+)",\s*(PRICING_FUNCNAME_\w+),[^,]+,\s*"(\w+)",\s*\d+,\s*ScaCategory::(\w+),\s*false,\s*false\s*\}', text):
            rows[method] = (labels[key], category)
            compatibility[method] = '', en
    else:
        for args in re.findall(r'^\s*FUNCDATAS?\(([^)]+)\)', text, re.M):
            name, *fields = [s.strip() for s in args.split(',')]
            if component:
                duplicate, hidden, count, category, *suffix = fields
            else:
                count, category, duplicate, hidden = fields
                suffix = []
            check(duplicate in ('UNIQUE','DOUBLE') and hidden in ('INTPAR','STDPAR'), args)
            label = labels[prefix+'_FUNCNAME_'+name]
            if duplicate == 'DOUBLE':
                label += suffix[0].strip('"') if suffix else '_ADD'
            check(re.fullmatch('[A-Z0-9_.]+', label), label)
            rows['get'+name] = (label,category.split('::')[-1])
    check(len(labels) == len(rows) > 0, (service, len(labels), len(rows)))
    for interface in interfaces:
        for result, method, params in methods(base/'idl/com/sun/star/sheet/addin'/(interface+'.idl')):
            label, category = rows.pop(method)
            types = []
            for item in params.split(','):
                match = re.fullmatch(r'\s*\[in\]\s*(.+?)\s+\w+\s*', item)
                check(match, item)
                types.append(arg_types[''.join(match[1].split())])
            # Help entries can describe several parameters with a single
            # label (MULTINOMIAL, GCD, LCM, IMSUM). Use the callable IDL.
            caller = 'CALLER' in types
            check(result in ('double','string','long') and 0 < len(types) <= 13
                  and types.count('CALLER') == caller and (not caller or types[0]=='CALLER')
                  and 'VARARGS' not in types[:-1], (method, types, caller))
            yield method, label, categories[category], types[caller:], caller, compatibility.pop(method)
    check(not rows and not compatibility, rows)


def generate(source):
    before, after, extra = slots(source)
    check((before,after,extra) == (13,7,3), 'UNO slot layout')
    entries = []
    aliases = []
    dispatch = []
    for service in services:
        functions_ = list(functions(source,service))
        start = len(entries)
        for method, label, category, args, caller, (de, en) in functions_:
            check(max(len(de.encode()), len(en.encode())) <= 16, (de, en))
            aliases.append(f'        {{"{de}","{en}"}},')
            codes = ', '.join('SC_ADDINARG_'+s for s in args)
            entries.append('    {"%s", "%s", "%s", %d, %s, {%s}},' %
                           (method,label,category,len(args),str(caller).lower(),codes))
        count = len(functions_)
        size = before + count + after + (extra if service == 'Analysis' else 0)
        dispatch.append(f'''    if (impl == "com.sun.star.sheet.addin.{service}Impl")
        return install(u"com.sun.star.sheet.addin.{service}"_ustr, {start}, {count}, {before}, {size});''')
    template = Path(__file__).with_name('calc-catalog251.inc').read_text()
    return (template.replace('        // ROWS', '\n'.join(entries))
            .replace('    // SERVICES', '\n'.join(dispatch))
            .replace('        // ALIASES', '\n'.join(aliases)))
