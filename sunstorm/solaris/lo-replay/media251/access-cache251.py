"""Bound generated officecfg parent references without caching a property value."""
from pathlib import Path
import sys

unit = Path('comphelper/source/misc/configuration.cxx')


def render(text):
    start = '    static std::map<OUString, css::uno::Reference< css::container::XNameAccess >> gAccessMap;'
    end = '    return it->second->getByName(childName);'
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) >= text.index(end):
        raise ValueError('unexpected configuration wrapper')
    return '#include <cstdio>\n#include <cstdlib>\n#include "access-cache251.hxx"\n' + text[:text.index(start)] + '''    using AccessRef = css::uno::Reference<css::container::XNameAccess>;
    struct Parents final : sst251::AccessCache<OUString, AccessRef> {
        ~Parents() {
            const char* marked = std::getenv("SST251_PHASE_MARKS");
            if (marked && marked[0] == '1' && !marked[1])
                std::fprintf(stderr, "parents251 %lu %lu %lu %lu %lu\\n",
                             queries, misses16, misses32, misses, evictions);
        }
    };
    static Parents parents;
    const auto idx = path.rfind('/');
    assert(idx != std::u16string_view::npos);
    // The last release can re-enter configuration. Drop it after unlocking.
    AccessRef retired;
    std::scoped_lock aGuard(gMutex);
    const auto childName = parents.leaf(path.substr(idx+1));
    const auto& parent = parents.lookup(path.substr(0, idx), [this](const OUString& key) {
        return AccessRef(access_->getByHierarchicalName(key), css::uno::UNO_QUERY_THROW);
    }, retired);
    return parent->getByName(childName);''' + text[text.index(end)+len(end):] + '''
// Preserve the two weak template exports of the private Solaris core.
// Section garbage collection removes this uncalled anchor.
[[gnu::used]] static void sstParentTemplateExports(
    std::map<OUString, css::uno::Reference<css::container::XNameAccess>>& map,
    OUString& name, css::uno::Reference<css::container::XNameAccess>& access)
{
    map.emplace(name, access);
}
'''


if __name__ == '__main__':
    src, out = map(Path, sys.argv[1:])
    target = out/unit
    if target.resolve() == (src/unit).resolve():
        raise ValueError('use an isolated output tree')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render((src/unit).read_text()))
    header = Path(__file__).with_name('access-cache251.hxx')
    (target.parent/header.name).write_bytes(header.read_bytes())
