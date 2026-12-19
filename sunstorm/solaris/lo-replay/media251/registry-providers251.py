"""Prepare private Solaris reader objects without modifying host UNOIDL tools."""
from pathlib import Path
import sys


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(before)
    return text.replace(before, after)


# Borrow the cursor or provider path only for a synchronous read. Modules
# escaping the lookup must still own a complete ancestry for later cursors.
PATH_CODE = r"""
class LookupPath251 {
    std::set<Map> const & base_;
    Map local_[8];
    unsigned used_ = 0;
    std::set<Map> overflow_;
public:
    explicit LookupPath251(std::set<Map> const & base): base_(base) {}

    bool enter(Map m) {
        if (base_.find(m) != base_.end())
            return false;
        for (unsigned i = 0; i != used_; ++i)
            if (local_[i].begin == m.begin && local_[i].size == m.size)
                return false;
        if (used_ == 8)
            return overflow_.insert(m).second;
        local_[used_++] = m;
        return true;
    }

    std::set<Map> materialize() const {
        auto result = base_;
        result.insert(local_, local_ + used_);
        result.insert(overflow_.begin(), overflow_.end());
        return result;
    }
};

"""


def lookup_reader(reader):
    reader = once(reader, 'enum Compare {', PATH_CODE + 'enum Compare {')
    signature = '\n    std::set<Map> && trace)'
    if reader.count(signature) != 2:
        raise ValueError('readEntity signatures changed')
    reader = reader.replace(signature, '\n    LookupPath251 const & trace)')
    reader = once(reader, 'std::set(map_.trace)', 'LookupPath251(map_.trace)')
    reader = once(reader, 'n, std::move(trace))', 'n, trace.materialize())')
    reader = once(reader, 'NestedMap map(map_);',
                  'Map current = map_.map;\n    LookupPath251 path(map_.trace);')
    reader = once(reader, 'std::set(map.trace)', 'path')
    reader = once(reader, 'map.trace.insert(map.map).second', 'path.enter(current)')
    if reader.count('map.map.') != 5:
        raise ValueError('provider map use changed')
    reader = reader.replace('map.map.', 'current.')
    return once(reader, """    if (mapSize == 0) {
        return 0;
    }
    sal_uInt32 n = mapSize / 2;
    MapEntry const * p = mapBegin + n;
    switch (compare(file, name, nameOffset, nameLength, p)) {
    case COMPARE_LESS:
        return findInMap(file, mapBegin, n, name, nameOffset, nameLength);
    case COMPARE_GREATER:
        return findInMap(
            file, p + 1, mapSize - n - 1, name, nameOffset, nameLength);
    default: // COMPARE_EQUAL
        break;
    }
    sal_uInt32 off = mapBegin[n].data.getUnsigned32();
    if (off == 0) {
        throw FileFormatException(
            file->uri, u"UNOIDL format: map entry data offset is null"_ustr);
    }
    return off;""", """    while (mapSize != 0) {
        sal_uInt32 n = mapSize / 2;
        MapEntry const * p = mapBegin + n;
        switch (compare(file, name, nameOffset, nameLength, p)) {
        case COMPARE_LESS:
            mapSize = n;
            continue;
        case COMPARE_GREATER:
            mapBegin = p + 1;
            mapSize -= n + 1;
            continue;
        default:
            sal_uInt32 off = p->data.getUnsigned32();
            if (off == 0)
                throw FileFormatException(
                    file->uri, u"UNOIDL format: map entry data offset is null"_ustr);
            return off;
        }
    }
    return 0;""")


def prepare(src, out):
    folder = src/'unoidl/source'
    header = (src/'include/unoidl/unoidl.hxx').read_text()
    if header.count('SAL_DLLPRIVATE ~') != 19:
        raise ValueError('Review provider destructor visibility')
    # Providers derive from these classes. Retain one implementation and one
    # set of type identities for exception handling across module boundaries.
    (out/'unoidl').mkdir()
    (out/'unoidl/unoidl.hxx').write_text(header.replace('SAL_DLLPRIVATE ~', '~'))
    text = (folder/'unoidl.cxx').read_text()
    text = once(text, '#include "unoidlprovider.hxx"', '''#include "unoidlprovider.hxx"
#include <osl/module.hxx>

namespace {
void readerAnchor251() {}
using Factory251 = unoidl::Provider* (*)(unoidl::Manager&, const OUString&, bool);

template<bool Legacy> unoidl::Provider* openReader251(
    unoidl::Manager& manager, const OUString& uri, bool tree)
{
    // Providers, entities and exceptions can outlive their original manager.
    // Pin only a successfully resolved module. A failed lookup can be retried.
    static Factory251 const factory = [&uri]() -> Factory251 {
        constexpr auto file = Legacy ? "libsstlegacy.so" : "libsstidl.so";
        constexpr auto symbol = Legacy ? "sst_legacy_v1" : "sst_idl_v1";
        osl::Module module;
        if (!module.loadRelative(readerAnchor251, file, SAL_LOADMODULE_NOW))
            throw unoidl::FileFormatException(uri, u"Cannot load "_ustr + OUString::createFromAscii(file));
        auto fn = reinterpret_cast<Factory251>(module.getFunctionSymbol(symbol));
        if (!fn)
            throw unoidl::FileFormatException(uri, u"Missing "_ustr + OUString::createFromAscii(symbol));
        module.release();
        return fn;
    }();
    return factory(manager, uri, tree);
}
}''')
    for old, flags in [('SourceTreeProvider(*this, uri)', (False, True)),
                       ('SourceFileProvider(this, uri)', (False, False)),
                       ('LegacyProvider(*this, uri)', (True, False))]:
        legacy, tree = [str(x).lower() for x in flags]
        text = once(text, 'return new detail::'+old+';',
                    f'return openReader251<{legacy}>(*this, uri, {tree});')
    (out/'manager.cxx').write_text(text)
    reader = (folder/'unoidlprovider.cxx').read_text()
    (out/'reader.cxx').write_text(once(lookup_reader(reader), 'osl_File_MapFlag_RandomAccess', '0'))


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
