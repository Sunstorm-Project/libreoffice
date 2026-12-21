"""Keep UNO discovery metadata separate from the first-use factory state."""
from pathlib import Path
import re
import sys


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(old)
    return text.replace(old, new)


def adapt(folder):
    header = folder / 'servicemanager.hxx'
    source = folder / 'servicemanager.cxx'
    h, s = header.read_text(), source.read_text()
    h = replace(h, 'OUString theConstructorName,', 'OString theConstructorName,')
    # Registry spans expire on the next XML read. Copy ASCII symbols directly
    # into their owned storage. Keep xmlreader's strict decoding for other bytes.
    s = replace(s, 'OUString attrConstructor;', 'OString attrConstructor;')
    s = replace(s, '''attrConstructor = reader_.getAttributeValue(false)
                .convertFromUtf8();''', '''auto const symbol = reader_.getAttributeValue(false);
            sal_Int32 i = 0;
            while (i < symbol.length && static_cast<unsigned char>(symbol.begin[i]) < 128)
                ++i;
            if (i == symbol.length && i != 0)
                attrConstructor = OString(symbol.begin, symbol.length);
            else
                attrConstructor = OUStringToOString(symbol.convertFromUtf8(), RTL_TEXTENCODING_UTF8);''')
    for field, literal, space in (
            ('attrLoader_', 'com.sun.star.loader.SharedLibrary', ''),
            ('attrEnvironment_', 'gcc3', '\n                ')):
        s = replace(s, f'{field} = reader_.getAttributeValue(false){space}.convertFromUtf8();',
                    f'''auto const value = reader_.getAttributeValue(false);
            {field} = value.equals(RTL_CONSTASCII_STRINGPARAM("{literal}"))
                ? u"{literal}"_ustr : value.convertFromUtf8();''')
    h = replace(h, 'OUString constructorName;', '''OString constructorName;
            OUString constructorSymbol() const {
                return OStringToOUString(constructorName, RTL_TEXTENCODING_UTF8);
            }''')
    h = replace(h, 'constructorFn(nullptr), status(STATUS_NEW), dispose(true)', 'status(STATUS_NEW)')
    h = replace(h, '''isSingleInstance(false), constructorFn(nullptr),
                factory1(theFactory1), factory2(theFactory2),
                component(std::move(theComponent)), status(STATUS_LOADED), dispose(true)
            { assert(theFactory1.is() || theFactory2.is()); }''',
                '''isSingleInstance(false),
                component(std::move(theComponent)), status(STATUS_LOADED)
            {
                assert(theFactory1.is() || theFactory2.is());
                ensureRuntime();
                runtime->factory1 = theFactory1;
                runtime->factory2 = theFactory2;
            }''')
    first = h.index('            WrapperConstructorFn constructorFn;')
    last = h.index('\n', h.index('            bool dispose;', first))
    fields = h[first:last].splitlines()
    fixed = [line for line in fields if line.endswith((' component;', ' status;'))]
    if len(fixed) != 2:
        raise ValueError(fields)
    live = '\n'.join('    '+line for line in fields if line and line not in fixed)
    h = h[:first] + '\n'.join(fixed) + '''
            struct Runtime {
''' + replace(live, 'bool dispose;', 'bool dispose = true;') + '''
            };
            std::unique_ptr<Runtime> runtime;

            // Allocate once under the manager lock or before publication.
            // The existing preload pass has exclusive access to the registry.
            void ensureRuntime() {
                if (!runtime)
                    runtime = std::make_unique<Runtime>();
            }''' + h[last:]
    for key in ('services', 'singletons'):
        s = replace(s, f'''    implementation_->{key}.push_back(name);
    data_->{key}[name].push_back(implementation_);''', f'''    if (name == implementation_->name)
        name = implementation_->name;
    auto const entry = data_->{key}.try_emplace(name).first;
    implementation_->{key}.push_back(entry->first);
    entry->second.push_back(implementation_);''')
    s = replace(s, 'implementation->constructorName, this', 'implementation->constructorSymbol(), this')
    s = replace(s, '<< implementation->constructorName)', '<< implementation->constructorSymbol())')
    s = replace(s, 'getFunctionSymbol(rEntry.second->constructorName)',
                'getFunctionSymbol(rEntry.second->constructorSymbol())')
    first = s.index('        std::unique_lock g(mutex);')
    last = s.index('void cppuhelper::ServiceManager::addSingletonContextEntries', first)
    fields = re.compile(r'\b(mutex|singleInstance|disposeInstance|constructorFn|factory[12]|dispose)\b')
    section = ''.join(line if line.lstrip().startswith('//') else fields.sub(r'runtime->\1', line)
                      for line in s[first:last].splitlines(keepends=True))
    s = s[:first] + section + s[last:]
    s = re.sub(r'(implementation|impl|rEntry\.second)->(mutex|disposeInstance|constructorFn|factory[12])\b',
               r'\1->runtime->\2', s)
    s = replace(s, '''            return;
        }
    }
    OUString uri;
    try {
        uri = cppu::bootstrap_expandUri''', '''            return;
        }
        implementation->ensureRuntime();
    }
    OUString uri;
    try {
        uri = cppu::bootstrap_expandUri''')
    s = replace(s, 'if (rEntry.second->shallDispose()) {',
                'if (rEntry.second->runtime && rEntry.second->shallDispose()) {', 2)
    s = replace(s, 'if (impl->status == Data::Implementation::STATUS_NEW) {',
                '''if (impl->status == Data::Implementation::STATUS_NEW) {
                impl->ensureRuntime();''')
    marker = '            if (!rEntry.second->constructorName.isEmpty() && fpFactory)'
    s = replace(s, marker, '            rEntry.second->ensureRuntime();\n'+marker)
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]) / 'cppuhelper/source')
