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
#include "component-ends.hxx"
// Three Python loaders and the i18npool and svt prefixed factories
// require explicit origins. The other stock URLs should stay deferred.
constexpr auto deferredCount251 = std::size(componentEnds251) - 5;
// Compare every row to its XML registration in the ordinary output dump.
template<class Registry>
void verifyComponents251(Registry const& catalog) {
    if constexpr (requires { catalog.components; }) {
        if constexpr (requires { catalog.components[0].pending; }) {
            std::size_t pending = 0;
            for (auto const& group : catalog.components) {
                assert(group.pending.isEmpty() == group.origin.is());
                pending += !group.pending.isEmpty();
            }
            assert(pending==deferredCount251);
        }
        assert(catalog.components.size()==std::size(componentEnds251));
        assert(catalog.components[8].end==32);
        std::size_t begin=0, index=0;
        for (auto const& group : catalog.components) {
            assert(group.end==componentEnds251[index++]);
            assert(group.end>begin && group.end<=catalog.rows.size());
            for (; begin<group.end; ++begin) {
                auto origin = catalog.originFor(begin);
                assert(origin.is() && origin==group.origin);
            }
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
// Isolate registry ownership from actual library loads. The first
// office implementation is the chart provider, with no singleton.
template<class Registry>
void lifecycle251(Registry& catalog, Data& data, OUString const& file, std::size_t base) {
    auto live = [&] {return __sanitizer_get_current_allocated_bytes()-base;};
    auto before = live();
    if constexpr (requires { typename Registry::Pending251; }) {
        std::vector<typename Registry::Pending251> liveFactories;
        catalog.contexts251([&](OUString const&, auto const& owner){
            liveFactories.push_back(owner);
        });
        // ServiceDocumenter owns both the script and util aliases.
        assert(liveFactories.size()==30 && !catalog.opened && data.singletons.empty());
        assert(catalog.pending251.size()==29);
        auto prepared = live();
        std::size_t count = 0;
        for (auto const& group : catalog.components)
            count += !group.pending.isEmpty();
        assert(count==deferredCount251);
        auto const& ticket=liveFactories.front();
        auto first=ticket->resolve(data);
        auto used=live();
        assert(catalog.opened==1 && ticket->resolve(data)==first && live()==used);
        std::printf("context metadata bytes %zu %zu %zu deferred %zu\n",before,prepared,used,count);
        std::map<OUString, typename Registry::Pending251> named;
        catalog.contexts251([&](OUString const& name, auto const& ticket){
            assert(named.emplace(name,ticket).second);
        });
        assert(named.at(u"com.sun.star.script.theServiceDocumenter"_ustr)==
               named.at(u"com.sun.star.util.theServiceDocumenter"_ustr));
        auto repeatedContexts=live();
        std::size_t aliases=0;
        for (const auto& factory : liveFactories)
            aliases+=factory->resolve(data)->singletons.size();
        assert(catalog.opened==29 && data.singletons.empty());
        std::printf("repeat context bytes %zu all owners %zu reverse names %zu slots %zu\n",
                    repeatedContexts,live(),aliases,catalog.pending251.size());
        // A normal service request must schedule disposal even if no
        // singleton was requested and the reverse map was never built.
        auto desktop=catalog.first(data,u"com.sun.star.frame.Desktop"_ustr);
        assert(desktop && !desktop->isSingleInstance && desktop->shallDispose());
        assert(desktop==named.at(u"com.sun.star.frame.theDesktop"_ustr)->resolve(data));
        assert(data.singletons.empty());
        for (auto const& factory : liveFactories)
            assert(factory->resolve(data)->shallDispose());
        catalog.mirror251(data);
        assert(named.size()==data.singletons.size());
        for (auto const& [name, handle] : named)
            assert(handle->resolve(data)==data.singletons.at(name)[0]);
    }
    catalog.singletons(data);
    assert(catalog.opened==29);
    auto bootstrap = live();
    if constexpr (requires { catalog.components[0].pending; }) {
        std::size_t pending = 0;
        for (auto const& group : catalog.components)
            pending += !group.pending.isEmpty();
        std::printf("deferred after singleton discovery %zu\n",pending);
        assert(catalog.components[9].pending==file);
    }
    auto first = catalog.open(data,32);
    assert(first->origin->rdbFile==file);
    auto opened = live();
    assert(catalog.open(data,32)==first);
    auto repeated = live();
    assert(opened==repeated);
    if constexpr (requires { catalog.components[0].pending; }) {
        assert(catalog.components[9].pending.isEmpty());
        assert(catalog.components[10].pending==file);
    }
    if constexpr (requires { catalog.retireOrigin251(file,[](auto const&){}); }) {
        auto count = catalog.opened;
        std::size_t retired = 0;
        bool found = false;
        catalog.retireOrigin251(file,[&](auto const& item){
            assert(item->origin->rdbFile==file);
            found |= item==first;
            ++retired;
        });
        assert(found && retired>=1 && catalog.opened==count && catalog.removed==871-32);
        assert(first->origin->rdbFile==file);
        first.reset();
        catalog.retireOrigin251(file,[](auto const&){assert(false);});
        if constexpr (requires { catalog.components[0].pending; })
            assert(catalog.components[10].pending==file);
        auto removed = live();
        catalog.singletons(data);
        std::printf("catalog bytes %zu %zu %zu %zu %zu %zu\n",before,bootstrap,opened,repeated,removed,live());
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

// Probe the generated recognizer independently of the ordinary XML
// parser so a candidate that silently never matches cannot pass.
template<typename C> void checkBootstrap251(std::vector<OUString> const& urls) {
    if constexpr (requires { C::limits251; }) {
        assert(urls.size()==2);
        typename C::Limit251 start{};
        for (auto const& url : urls) {
            xmlreader::XmlReader reader(url);
            std::string bytes(reader.initialXml251());
            auto stop = C::limits251[start.links!=0];
            auto matches = [&]{return C::matches251(bytes,start,stop);};
            assert(matches());
            for (size_t pos=0; pos<bytes.size(); pos+=131) {
                bytes[pos] ^= 1;
                assert(!matches());
                bytes[pos] ^= 1;
            }
            bytes.back() = ' ';
            assert(!matches());
            bytes.pop_back();
            assert(!matches());
            start = stop;
        }
    }
}

int main(int argc, char** argv) {
    assert(argc >= 3);
    bool suite = std::string_view(argv[1]) == "suite";
    bool indexed = std::string_view(argv[1]) != "mutable";
    std::vector<OUString> urls;
    for (int i=2; i<argc; ++i) urls.push_back(OUString::fromUtf8(argv[i]));
    if (suite) checkBootstrap251<Catalog>(urls);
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
                if (std::string_view(argv[1]) == "lifetime") {
                    lifecycle251(c,data,urls.at(1),before);
                    continue;
                }
                if (!i) verifyNames251(c, data);
                if (suite && !i) verifyComponents251(c);
                c.singletons(data);
                if (!i) verifyNames251(c, data);
                if (suite) {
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
