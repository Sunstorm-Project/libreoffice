// Build with -I pointing to the adapted registry source and Boost.
#include "compact251.hxx"
#include <boost/container/map.hpp>
#include <boost/container/options.hpp>
#include <cassert>
#include <random>

using Options = boost::container::tree_assoc_options<boost::container::optimize_size<true>>::type;
using Key = unsigned;
using Value = std::shared_ptr<unsigned>;
using Map = boost::container::map<Key, Value, std::less<Key>,
    configmgr::Compact251<std::pair<const Key, Value>>, Options>;

int main() {
    std::mt19937 gen(251);
    Map m;
    std::map<Key, Value> control;
    auto pinned = m.insert(Map::value_type(0, std::make_shared<unsigned>(0))).first;
    auto* address = &pinned->second;
    control[0] = *address;
    for (unsigned i = 0; i < 50000; ++i) {
        Key k = 1 + gen() % 2048;
        auto value = std::make_shared<unsigned>(i);
        switch (gen() % 4) {
            case 0:
                assert(m.insert(Map::value_type(k, value)).second ==
                       control.emplace(k, value).second);
                break;
            case 1:
                m[k] = control[k] = value;
                break;
            case 2:
                assert(m.erase(k) == control.erase(k));
                break;
            default:
                if (auto it = m.find(k); it != m.end()) {
                    assert(control.at(k) == it->second);
                    m.erase(it);
                    control.erase(k);
                } else {
                    assert(!control.count(k));
                }
        }
        assert(&pinned->second == address && m.size() == control.size());
        if (i % 251 == 0) {
            Map clone(m), target;
            std::swap(clone, target);
            auto j = control.begin();
            for (auto const& entry: target) {
                assert(j != control.end() && j->first == entry.first && j->second == entry.second);
                ++j;
            }
            assert(j == control.end() && clone.empty());
        }
    }
    m.clear();
    using Entry = Map::stored_allocator_type::value_type;
    assert(configmgr::Pages251<Entry>::pool().index.empty());
}
