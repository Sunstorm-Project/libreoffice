// SPDX-License-Identifier: MPL-2.0
// Included after the actual catalog and XML Parser, without starting services.
extern "C" std::size_t __sanitizer_get_current_allocated_bytes();
#include <ctime>
#include <map>

namespace {
using Data = cppuhelper::ServiceManager::Data;
using Catalog = Data::Catalog251;
std::size_t allocations, requested;
bool measuring;

void emit(OUString const& text) {
    auto bytes = OUStringToOString(text, RTL_TEXTENCODING_UTF8);
    std::printf("%d:", bytes.getLength());
    std::fwrite(bytes.getStr(), 1, bytes.getLength(), stdout);
}
// The two packaged registries have 9 and 122 nonempty components.
// Compare every row to its XML registration in the ordinary output dump.
template<class Registry>
void verifyComponents251(Registry const& catalog) {
    if constexpr (requires { catalog.components; }) {
        assert(catalog.components.size()==131);
        assert(catalog.components[8].end==32);
        std::size_t begin=0;
        for (auto const& group : catalog.components) {
            assert(group.end>begin && group.end<=catalog.rows.size());
            for (; begin<group.end; ++begin)
                assert(catalog.originFor(begin)==group.origin);
        }
        assert(begin==catalog.rows.size());
    }
}
// Count directly from XML slots before using the advertised count to
// allocate the output. Older control builds returned a provider map.
template<class Registry>
std::size_t records251(Registry const& catalog) {
    if constexpr (requires { catalog.count251(); })
        return catalog.count251();
    return catalog.slots.size();
}
template<class Registry>
void verifyShared251(Registry const& catalog) {
    if constexpr (requires { catalog.shared251; }) {
        assert(catalog.shared251==1963);
        assert(catalog.slots.capacity()==0);
        assert(catalog.tails.compact.capacity()==0);
    }
}
template<class Registry>
void verifyNames251(Registry& catalog, Data& data) {
    if constexpr (requires { catalog.keys(data, nullptr); }) {
        auto opened = catalog.opened;
        std::map<OUString, unsigned> expected;
        for (std::size_t j = 0; j != records251(catalog); ++j) {
            auto slot = catalog.slot(j);
            if (slot.kind() == Catalog::Service)
                expected.emplace(catalog.text(slot.name), 0);
        }
        assert(catalog.keys(data, nullptr) == expected.size());
        std::vector<OUString> names(expected.size());
        assert(catalog.keys(data, names.data()) == expected.size());
        for (auto const& name : names)
            assert(++expected.at(name) == 1);
        assert(catalog.opened == opened);
    }
}
void dump(Data& data) {
    std::map<OUString, std::shared_ptr<Data::Implementation>> all(
        data.namedImplementations.begin(), data.namedImplementations.end());
    for (auto const& [key, entry] : all) {
        emit(key);
        emit(entry->origin->loader);
        emit(entry->origin->uri);
        emit(entry->origin->environment);
        emit(entry->origin->prefix);
        emit(entry->origin->rdbFile);
        auto ctor = entry->constructorBytes();
        std::printf(" %d %d:", int(entry->isSingleInstance), ctor.getLength());
        std::fwrite(ctor.getStr(), 1, ctor.getLength(), stdout);
        for (auto const& name : entry->services) { std::putchar('S'); emit(name); }
        for (auto const& name : entry->singletons) { std::putchar('T'); emit(name); }
        std::putchar('\n');
    }
}
}

extern "C" void __sanitizer_malloc_hook(const volatile void*, size_t size) {
    if (measuring) { ++allocations; requested += size; }
}

int main(int argc, char** argv) {
    assert(argc >= 3);
    bool suite = std::string_view(argv[1]) == "suite";
    bool indexed = std::string_view(argv[1]) != "mutable";
    std::vector<OUString> urls;
    for (int i=2; i<argc; ++i) urls.push_back(OUString::fromUtf8(argv[i]));
    try {
        for (int i=0; i<(suite ? 21 : 1); ++i) {
            Data data;
            auto before = __sanitizer_get_current_allocated_bytes();
            auto start = std::clock();
            allocations = requested = 0;
            measuring = true;
            if (indexed) data.catalog251 = std::make_shared<Catalog>();
            for (auto const& url : urls) Parser(url, {}, &data);
            measuring = false;
            auto end = std::clock();
            auto delta = __sanitizer_get_current_allocated_bytes() - before;
            if (indexed) {
                auto& c = *data.catalog251;
                assert(c.opened == 0 && data.namedImplementations.empty());
                if (!i) verifyNames251(c, data);
                c.singletons(data);
                if (!i) verifyNames251(c, data);
                if (suite) {
                    if (!i) verifyComponents251(c);
                    verifyShared251(c);
                    assert(c.rows.size()==871 && records251(c)==1963 && c.opened==29);
                    assert(c.wide.empty() && c.extended.empty());
                    if (i) std::fprintf(stderr, "%zu %zu %zu %.3f\n", allocations, requested,
                                         delta, 1e6*(end-start)/CLOCKS_PER_SEC);
                }
                assert(!c.first(data,u"not.registered"_ustr));
                if (i) continue;
                for (std::size_t j=0; j<records251(c); ++j) {
                    auto s = c.slot(j);
                    if (s.kind() != Catalog::Service) continue;
                    auto key = c.text(s.name);
                    auto item = c.first(data,key);
                    assert(item && item == c.first(data,key));
                    Data::Providers list;
                    c.enumerate(data,key,list);
                    assert(list.size() && list[0]==item);
                    emit(key);
                    for (std::size_t k=0; k<list.size(); ++k) emit(list[k]->name);
                    std::putchar('\n');
                }
                data.expand251();
            }
            dump(data);
        }
    } catch (css::registry::InvalidRegistryException const& e) {
        measuring = false;
        std::puts("invalid"); emit(e.Message); return 3;
    } catch (css::container::NoSuchElementException const& e) {
        measuring = false;
        std::puts("missing"); emit(e.Message); return 4;
    } catch (css::uno::RuntimeException const& e) {
        measuring = false;
        std::puts("runtime"); emit(e.Message); return 5;
    }
    assert(!std::ferror(stdout));
}
