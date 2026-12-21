"""Keep UNO discovery metadata separate from the first-use factory state."""
from pathlib import Path
import re
import sys


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(old)
    return text.replace(old, new)


def share_components(h, s):
    # Keep the registry identity with the component, including for factories
    # that survive removal of their registration. Never pool across contexts.
    start = h.index('            Implementation(\n')
    stop = h.index('            Implementation(\n', start + 1)
    old = h[start:stop]
    if 'OUString theRdbFile' not in old or 'status(STATUS_NEW)' not in old:
        raise ValueError(old)
    fields = '''            OUString loader;
            OUString uri;
            OUString environment;'''
    h = replace(h, fields + '\n', '')
    h = replace(h, '            OUString prefix;\n', '')
    h = replace(h, '''            css::uno::Reference< css::uno::XComponentContext > alienContext;
            OUString rdbFile;''', '')
    h = replace(h, '#include <memory>', '''#include <memory>
#include <rtl/ref.hxx>
#include <osl/module.h>
#include <salhelper/simplereferenceobject.hxx>''')
    h = replace(h, old, '''            struct Registration final : salhelper::SimpleReferenceObject {
                using Context = css::uno::Reference<css::uno::XComponentContext>;
                Registration() = default;
                Registration(OUString l, OUString u, OUString e, OUString p, Context c, OUString r):
                    loader(std::move(l)), uri(std::move(u)), environment(std::move(e)),
                    prefix(std::move(p)), alienContext(std::move(c)), rdbFile(std::move(r)) {}
                OUString const loader, uri, environment, prefix;
                Context const alienContext;
                OUString const rdbFile;
                // Borrow only successful process-lifetime loads. Both fields
                // are protected by the owning ServiceManager's m_aMutex.
                OUString resolved;
                oslModule module = nullptr;
            };
            using Origin = rtl::Reference<Registration>;
            Origin origin;

            Implementation(OUString theName, Origin source, OString symbol, bool single):
                origin(std::move(source)), name(std::move(theName)),
                constructorName(std::move(symbol)), isSingleInstance(single), status(STATUS_NEW)
            {}

''')
    h = replace(h, 'name(std::move(theName)), isSingleInstance(false),',
                'origin(new Registration), name(std::move(theName)), isSingleInstance(false),')
    h = replace(h, 'enum Status {', 'enum Status : unsigned char {')
    h = replace(h, '            Status status;\n', '')
    h = replace(h, '            bool isSingleInstance;', '''            bool isSingleInstance;
            Status status;''')
    h = replace(h, 'component(std::move(theComponent)), status(STATUS_LOADED)',
                'status(STATUS_LOADED), component(std::move(theComponent))')
    impl = 'cppuhelper::ServiceManager::Data::Implementation'
    s = replace(s, '    OUString attrLoader_;', f'    {impl}::Origin origin_;\n    OUString attrLoader_;')
    s = replace(s, '#endif\n}\n\nvoid Parser::handleImplementation()', f'''#endif
    origin_ = new {impl}::Registration(
        std::move(attrLoader_), std::move(attrUri_), std::move(attrEnvironment_),
        std::move(attrPrefix_), alienContext_, reader_.getUrl());
}}

void Parser::handleImplementation()''')
    s = replace(s, '            if (attrEnvironment_.isEmpty()) {\n                throw css::registry::InvalidRegistryException(\n                    reader_.getUrl()\n                     + ": <implementation>',
                '            if (origin_->environment.isEmpty()) {\n                throw css::registry::InvalidRegistryException(\n                    reader_.getUrl()\n                     + ": <implementation>')
    s = replace(s, '''attrName, attrLoader_, attrUri_, attrEnvironment_, attrConstructor,
            attrPrefix_, attrSingleInstance, alienContext_, reader_.getUrl()''',
                'attrName, origin_, std::move(attrConstructor), attrSingleInstance')
    s = replace(s, '''name, readLegacyRdbString(uri, implKey, u"UNO/ACTIVATOR"_ustr),
                readLegacyRdbString(uri, implKey, u"UNO/LOCATION"_ustr), "", "", "", false,
                css::uno::Reference< css::uno::XComponentContext >(), uri''',
                '''name, Data::Implementation::Origin(new Data::Implementation::Registration(
                    readLegacyRdbString(uri, implKey, u"UNO/ACTIVATOR"_ustr),
                    readLegacyRdbString(uri, implKey, u"UNO/LOCATION"_ustr),
                    OUString(), OUString(), css::uno::Reference<css::uno::XComponentContext>(), uri)),
                OString(), false''')
    s = re.sub(r'(implementation|j->second|rEntry\.second)->(loader|uri|environment|prefix|alienContext|rdbFile)\b',
               r'\1->origin->\2', s)
    return h, s


def reuse_module(folder, s):
    header = folder / 'loadsharedlibcomponentfactory.hxx'
    source = folder / 'shlib.cxx'
    signature = '''WrapperConstructorFn loadRegisteredConstructor(
    OUString const & uri, OUString const & environment, OUString const & implementation,
    OString const & symbol, oslModule & handle)'''
    anchor = 'void loadSharedLibComponentFactory('
    h = replace(header.read_text(), anchor, signature + ';\n\n' + anchor)
    anchor = 'void cppuhelper::detail::loadSharedLibComponentFactory('
    body = signature.replace('WrapperConstructorFn loadRegisteredConstructor',
                             'cppuhelper::WrapperConstructorFn cppuhelper::detail::loadRegisteredConstructor')
    body += r'''
{
    assert(!environment.isEmpty() && !symbol.isEmpty());
    osl::Module owned;
    if (!handle && !owned.load(uri, SAL_LOADMODULE_LAZY | SAL_LOADMODULE_GLOBAL)) {
        throw css::loader::CannotActivateFactoryException(
            "loading component library <" + uri + "> failed",
            css::uno::Reference<css::uno::XInterface>());
    }
    oslModule module = handle ? handle : static_cast<oslModule>(owned);
    bool ascii = true;
    for (char c : std::string_view(symbol)) {
        if (!c || static_cast<unsigned char>(c) >= 128) {
            ascii = false;
            break;
        }
    }
    auto fp = ascii ? osl_getAsciiFunctionSymbol(module, symbol.getStr())
                    : osl_getFunctionSymbol(module, OStringToOUString(symbol, RTL_TEXTENCODING_UTF8).pData);
    if (!fp) {
        throw css::loader::CannotActivateFactoryException(
            "no constructor symbol \"" + OStringToOUString(symbol, RTL_TEXTENCODING_UTF8)
            + "\" in component library <" + uri + ">",
            css::uno::Reference<css::uno::XInterface>());
    }
    auto current = css::uno::Environment::getCurrent();
    auto result = mapConstructorFn(current, getEnvironment(environment, implementation),
                                   reinterpret_cast<ImplementationConstructorFn *>(fp));
    // Match the normal loader's release policy, only after mapping succeeds.
    owned.release();
    handle = module;
    return result;
}

'''
    c = replace(source.read_text(), anchor, body + anchor)
    s = replace(s, '    cppuhelper::WrapperConstructorFn ctor;\n    css::uno::Reference< css::uno::XInterface > f0;',
                '''    oslModule loaded = nullptr;
    cppuhelper::WrapperConstructorFn ctor;
    css::uno::Reference< css::uno::XInterface > f0;''')
    s = replace(s, '''        cppuhelper::detail::loadSharedLibComponentFactory(
            uri, implementation->origin->environment,
            implementation->origin->prefix, implementation->name,
            implementation->constructorSymbol(), this, &ctor, &f0);''',
                '''        auto const & origin = *implementation->origin;
        if (!implementation->constructorName.isEmpty() && !origin.environment.isEmpty()) {
            {
                std::unique_lock guard(m_aMutex);
                if (origin.resolved == uri)
                    loaded = origin.module;
            }
            ctor = cppuhelper::detail::loadRegisteredConstructor(
                uri, origin.environment, implementation->name, implementation->constructorName, loaded);
        } else {
            cppuhelper::detail::loadSharedLibComponentFactory(
                uri, origin.environment, origin.prefix, implementation->name,
                implementation->constructorSymbol(), this, &ctor, &f0);
        }''')
    anchor = '        implementation->status = Data::Implementation::STATUS_LOADED;'
    s = replace(s, anchor, '''        if (loaded) {
            implementation->origin->resolved = uri;
            implementation->origin->module = loaded;
        }
''' + anchor)
    header.write_text(h)
    source.write_text(c)
    return s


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
    h, s = share_components(h, s)
    s = reuse_module(folder, s)
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]) / 'cppuhelper/source')
