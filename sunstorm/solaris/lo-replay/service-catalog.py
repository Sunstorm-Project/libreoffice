"""Index XML registrations in parser order. Defer complete UNO objects."""
from pathlib import Path
import sys


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('review service catalog site: ' + old)
    return source.replace(old, new)


def local_symbols(s):
    # The XML reader may reuse its scratch buffer on the next attribute.
    # Hold short ASCII symbols on this parser frame until name and flags
    # are all known. Dynamic insertions still require an owning OString.
    s = once(s, '    OString attrConstructor;', '''    OString attrConstructor;
    char localSymbol251[128];
    sal_Int32 localLength251 = 0;''')
    s = once(s, 'if (!attrConstructor.isEmpty()) {',
             'if (localLength251 || !attrConstructor.isEmpty()) {')
    s = once(s, '''            if (i == symbol.length && i != 0)
                attrConstructor = OString(symbol.begin, symbol.length);''',
             '''            if (data_->catalog251 && i == symbol.length && i > 0
                && i <= static_cast<sal_Int32>(sizeof localSymbol251)) {
                std::copy_n(symbol.begin, i, localSymbol251);
                localLength251 = i;
            } else if (i == symbol.length && i != 0)
                attrConstructor = OString(symbol.begin, symbol.length);''')
    s = once(s, 'if (attrConstructor.isEmpty()) {',
             'if (!localLength251 && attrConstructor.isEmpty()) {')
    return once(s, '''        if (data_->catalog251->insert(attrName, origin_, std::move(attrConstructor),
                                      attrSingleInstance))''',
                '''        const auto symbol = localLength251
            ? std::string_view(localSymbol251, localLength251) : std::string_view(attrConstructor);
        if (data_->catalog251->insert(attrName, origin_, symbol, attrSingleInstance))''')


def adapt(folder):
    header = folder/'servicemanager.hxx'
    source = folder/'servicemanager.cxx'
    h, s = header.read_text(), source.read_text()
    h = once(h, '        NamedImplementations namedImplementations;', '''        struct Catalog251;
        std::shared_ptr<Catalog251> catalog251;
        void expand251();
        NamedImplementations namedImplementations;''')
    code = Path(__file__).with_suffix('.inc').read_text()
    s = once(s, '#include "servicemanager.hxx"', '''#include "servicemanager.hxx"
#include <cstdio>
#include <cstdlib>

''' + code)
    s = once(s, '    OUString attrLoader_;', '''    OUString currentName251_;
    OUString attrLoader_;''')
    start = s.index('    implementation_ =\n        std::make_shared<cppuhelper::')
    end = s.index('        throw css::registry::InvalidRegistryException(', start)
    if 'namedImplementations.emplace(attrName, implementation_)' not in s[start:end]:
        raise ValueError('review registration')
    s = s[:start]+'''    currentName251_ = attrName;
    if (data_->catalog251) {
        if (data_->catalog251->insert(attrName, origin_, std::move(attrConstructor),
                                      attrSingleInstance))
            return;
    } else {
        implementation_ =
            std::make_shared<cppuhelper::ServiceManager::Data::Implementation>(
                attrName, origin_, std::move(attrConstructor), attrSingleInstance);
        if (data_->namedImplementations.emplace(attrName, implementation_).second)
            return;
    }
    {
''' + s[end:]
    s = once(s, 'auto const& id = implementation_->name;', 'auto const& id = currentName251_;')
    for kind in ('Service', 'Singleton'):
        line = '    auto const entry = data_->'+kind.lower()+'s.try_emplace(name).first;'
        s = once(s, line, '''    if (data_->catalog251) {
        data_->catalog251->append(name, cppuhelper::ServiceManager::Data::Catalog251::'''+kind+''');
        return;
    }
'''+line)
    # Temporary Data used by insertRdbFiles never owns an index. A legacy
    # registry in a mixed initial sequence switches to ordinary writable maps.
    begin = 'void cppuhelper::ServiceManager::init(std::u16string_view rdbUris) {'
    s = once(s, begin, begin + '''
    if (data_.namedImplementations.empty() && data_.dynamicImplementations.empty()
        && !data_.catalog251)
        data_.catalog251 = std::make_shared<Data::Catalog251>();''')
    s = once(s, '\n}\n\nvoid cppuhelper::ServiceManager::readRdbDirectory(', '''
    if (data_.catalog251) {
        data_.catalog251->singletons(data_);
        data_.catalog251->trace(data_, "init");
    }
}

void cppuhelper::ServiceManager::readRdbDirectory(''')
    s = once(s, '    Registry reg;', '''    if (data_.catalog251) {
        data_.catalog251->singletons(data_);
        data_.expand251();
    }
    Registry reg;''')
    s = once(s, '    if (data_.services.size() > o3tl::make_unsigned(SAL_MAX_INT32)) {',
             '''    Data::ImplementationMap keys251;
    if (data_.catalog251)
        data_.catalog251->keys(data_, keys251);
    auto const& available251 = data_.catalog251 ? keys251 : data_.services;
    if (available251.size() > o3tl::make_unsigned(SAL_MAX_INT32)) {''')
    s = once(s, 'comphelper::mapKeysToSequence(data_.services)',
             'comphelper::mapKeysToSequence(available251)')
    s = once(s, '        !(data_.namedImplementations.empty()', '''        (data_.catalog251 && data_.catalog251->removed < data_.catalog251->rows.size()) ||
        !(data_.namedImplementations.empty()''')
    s = once(s, '''        Data::ImplementationMap::const_iterator i(
            data_.services.find(aServiceName));
        if (i != data_.services.end()) {
            impls = i->second;
        }''', '''        if (data_.catalog251)
            data_.catalog251->enumerate(data_, aServiceName, impls);
        else if (auto i = data_.services.find(aServiceName); i != data_.services.end())
            impls = i->second;''')
    start = s.index('        Data::ImplementationMap::const_iterator i(\n            data_.services.find(specifier));')
    end = s.index('        assert(impl);', start)
    lookup = ''.join('    '+line if line.strip() else line
                     for line in s[start:end].splitlines(keepends=True))
    s = s[:start]+'''        if (data_.catalog251) {
            impl = data_.catalog251->first(data_, specifier);
            if (!impl)
                return {};
        } else {
''' + lookup + '        }\n' + s[end:]
    # Later registrations keep their ordinary ownership, origin and context.
    # Removal of an indexed implementation must also retire all its aliases.
    s = once(s, 'return data_.namedImplementations.find(rEntry.first)',
             '''return (data_.catalog251 && data_.catalog251->named(rEntry.first))
                    || data_.namedImplementations.find(rEntry.first)''')
    marker = '        for (const auto& rUri : uris)\n        {'
    s = once(s, marker, marker + '''
            if (data_.catalog251)
                data_.catalog251->retireUnused(rUri);''')
    s = once(s, '''                    removeFromImplementationMap(
                        &data_.services, j->second->services, j->second);''',
             '''                    if (!data_.catalog251 || !data_.catalog251->retire(j->first))
                        removeFromImplementationMap(
                            &data_.services, j->second->services, j->second);''')
    marker = '        Data::NamedImplementations::iterator i(\n            data_.namedImplementations.find(name));'
    s = once(s, marker, '''        bool indexed251 = data_.catalog251 && data_.catalog251->retire(name);
''' + marker)
    s = once(s, '''        if (i == data_.namedImplementations.end()) {
            throw css::container::NoSuchElementException(''',
             '''        if (i == data_.namedImplementations.end()) {
            if (indexed251)
                return;
            throw css::container::NoSuchElementException(''')
    before, after = s.split('void cppuhelper::ServiceManager::removeImplementation(')
    s = before + 'void cppuhelper::ServiceManager::removeImplementation(' + once(after,
             '''        removeFromImplementationMap(
            &data_.services, i->second->services, i->second);''',
             '''        if (!indexed251)
            removeFromImplementationMap(
                &data_.services, i->second->services, i->second);''')
    s = once(s, '    std::cerr << "preload:";', '    data_.expand251();\n    std::cerr << "preload:";')
    s = once(s, '        data_.namedImplementations.swap(clear.namedImplementations);',
             '''        if (data_.catalog251)
            data_.catalog251->trace(data_, "dispose");
        data_.catalog251.swap(clear.catalog251);
        data_.namedImplementations.swap(clear.namedImplementations);''')
    source.write_text(local_symbols(s))
    header.write_text(h)


if __name__ == '__main__':
    adapt(Path(sys.argv[1])/'cppuhelper/source')
