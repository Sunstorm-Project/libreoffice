"""Use Boost's compact red-black links for private registry node maps."""
from pathlib import Path
import sys

path = Path(sys.argv[1]) / 'nodemap.hxx'
old = '''using NodeMapImpl=std::map<OUString,rtl::Reference<Node>,LengthContentsCompare,
    Compact251<std::pair<const OUString,rtl::Reference<Node>>>>;'''
new = '''using NodeMapOptions251 = boost::container::tree_assoc_options<
    boost::container::optimize_size<true>>::type;
using NodeMapImpl=boost::container::map<OUString,rtl::Reference<Node>,LengthContentsCompare,
    Compact251<std::pair<const OUString,rtl::Reference<Node>>>, NodeMapOptions251>;'''
source = path.read_text()
if source.count(old) != 1:
    raise ValueError('Review compact registry allocator')
path.write_text('#include <boost/container/map.hpp>\n#include <boost/container/options.hpp>\n'
                + source.replace(old, new))

# The previous std::map instantiation exported this weak C++ object.
# Keep its address observable in exactly one translation unit for ABI parity.
unit = path.with_suffix('.cxx')
unit.write_text(unit.read_text() + '''
namespace {
[[gnu::used]] constexpr auto const& registryPiecewise251 = std::piecewise_construct;
}
''')
