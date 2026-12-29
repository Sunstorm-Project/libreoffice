# SPDX-License-Identifier: MPL-2.0
"""Read mandatory parents through the local UNO manager in provider order."""
from pathlib import Path
import sys


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old,new)


def adapt(out, source):
    header = out/'unoidl/unoidl.hxx'
    h = header.read_text()
    anchor = '    Manager() {}'
    h = replace(h,anchor,anchor+'''

    bool mandatoryBases251(OUString const& name, std::vector<OUString>& result) const;''')
    provider = (source/'unoidl/source/unoidlprovider.hxx').read_text()
    anchor = '    explicit UnoidlProvider(OUString const & uri);'
    provider = replace(provider,anchor,anchor+'''

    enum class Query251 { Missing, Other, Interface };
    Query251 mandatoryBases251(OUString const& name, std::vector<OUString>& result) const;''')
    manager = out/'manager.cxx'
    anchor = 'rtl::Reference< Entity > Manager::findEntity('
    code = replace(manager.read_text(),anchor,'''bool Manager::mandatoryBases251(OUString const& name, std::vector<OUString>& result) const
{
    osl::MutexGuard guard(mutex_);
    for (auto const& provider : providers_) {
        if (auto* binary = dynamic_cast<detail::UnoidlProvider const*>(provider.get())) {
            using Query = detail::UnoidlProvider::Query251;
            auto found = binary->mandatoryBases251(name, result);
            if (found != Query::Missing)
                return found == Query::Interface;
        } else {
            // The legacy and source providers own their entity semantics.
            auto entity = provider->findEntity(name);
            if (!entity.is())
                continue;
            if (entity->getSort() != Entity::SORT_INTERFACE_TYPE)
                return false;
            auto const& bases = static_cast<InterfaceTypeEntity*>(
                entity.get())->getDirectMandatoryBases();
            std::vector<OUString> names;
            names.reserve(bases.size());
            for (auto const& base : bases)
                names.push_back(base.name);
            result.swap(names);
            return true;
        }
    }
    return false;
}

''' + anchor)
    reader = out/'reader.cxx'
    text = reader.read_text()
    start = text.index('rtl::Reference< Entity > UnoidlProvider::findEntity(')
    end = text.index('UnoidlProvider::~UnoidlProvider()', start)
    body = text[start:end]
    finder = replace(body,'''rtl::Reference< Entity > UnoidlProvider::findEntity(OUString const & name) const
{
    Map current = map_.map;
    LookupPath251 path(map_.trace);''','''static sal_uInt32 findOffset251(NestedMap const& map_, rtl::Reference<MappedFile> const& file_,
                                LookupPath251& path, OUString const& name)
{
    Map current = map_.map;''')
    finder = replace(finder,'''            return cgroup
                ? rtl::Reference< Entity >()
                : readEntity(file_, off, path);''','''            return cgroup ? 0 : off;''')
    if finder.count('return rtl::Reference< Entity >();') != 3:
        raise ValueError('review provider lookup')
    finder = finder.replace('return rtl::Reference< Entity >();','return 0;')
    # Keep the exact type-name and annotation rules in sync with readEntity.
    block = text[text.index('    case 5: // interface type'):start]
    before = block.index('            sal_uInt32 n = file->read32(offset + 1);')
    prefix = block[before:block.index('            n = file->read32(offset);',before)]
    prefix = replace(prefix,'std::vector< AnnotatedReference > mandBases;', 'std::vector<OUString> mandBases;')
    prefix = replace(prefix,'mandBases.reserve(n);','''if (sal_uInt64(offset) + 4 * sal_uInt64(n) > file->size)
                throw FileFormatException(file->uri, u"UNOIDL format: truncated base list"_ustr);
            mandBases.reserve(n);''')
    prefix = replace(prefix,'''mandBases.emplace_back(
                    base, readAnnotations(annotated, file, offset, &offset));''',
        '''if (annotated)
                    readAnnotations(true, file, offset, &offset);
                mandBases.push_back(std::move(base));''')
    prefix = '\n'.join(line[8:] for line in prefix.splitlines())
    text = text[:start]+finder+'''rtl::Reference< Entity > UnoidlProvider::findEntity(OUString const & name) const
{
    LookupPath251 path(map_.trace);
    auto off = findOffset251(map_, file_, path, name);
    if (!off)
        return {};
    return readEntity(file_, off, path);
}

UnoidlProvider::Query251 UnoidlProvider::mandatoryBases251(
    OUString const& name, std::vector<OUString>& result) const
{
    LookupPath251 path(map_.trace);
    auto offset = findOffset251(map_, file_, path, name);
    if (!offset)
        return Query251::Missing;
    auto const& file = file_;
    int v = file->read8(offset);
    if ((v & 0x3F) != 5) {
        // Diagnose malformed kinds through the original provider. A present
        // non-interface masks later providers just as in Manager::findEntity.
        readEntity(file, offset, path);
        return Query251::Other;
    }
    bool annotated = (v & 0x40) != 0;
''' + prefix + '''
    result.swap(mandBases);
    return Query251::Interface;
}

''' + text[end:]
    local = out/'cppuhelper/source/query-local251.inc'
    query = local.read_text()
    query = mandatory(query)
    header.write_text(h)
    (out/'unoidlprovider.hxx').write_text(provider)
    manager.write_text(code)
    reader.write_text(text)
    local.write_text(query)


def mandatory(query):
    a = query.index('            auto entity = registry->findEntity(name);')
    b = query.index('            return names;',a)
    if query[a:b].count('getDirectMandatoryBases()') != 1:
        raise ValueError('review local base consumer')
    query = query[:a]+'''            std::vector<OUString> names;
            if (!registry->mandatoryBases251(name, names))
                invalid(name);
''' + query[b:]
    return query


if __name__ == '__main__':
    adapt(*map(Path,sys.argv[1:]))
