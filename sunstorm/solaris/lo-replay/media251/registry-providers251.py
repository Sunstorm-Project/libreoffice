"""Prepare private Solaris reader objects without modifying host UNOIDL tools."""
from pathlib import Path
import sys


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(before)
    return text.replace(before, after)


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
    (out/'reader.cxx').write_text(once(reader, 'osl_File_MapFlag_RandomAccess', '0'))


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
