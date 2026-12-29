// SPDX-License-Identifier: MPL-2.0
#include "components.hxx"
#include "groupnode.hxx"
#include "propertynode.hxx"
#include "rootaccess.hxx"
#include <com/sun/star/beans/XMultiPropertySet.hpp>
#include <com/sun/star/container/XNameAccess.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>
#include <cppuhelper/component_context.hxx>
#include <cassert>
#include <ctime>
#include <cppuhelper/implbase.hxx>
#include <com/sun/star/lang/XMultiComponentFactory.hpp>
#include <cstdio>
#include <map>

extern "C" std::size_t __sanitizer_get_current_allocated_bytes();
// The test executes discovery serially. Count allocation requests separately
// from ASan's estimate of retained allocation bytes.
static thread_local unsigned requests;
extern "C" __attribute__((no_sanitize_address)) void __sanitizer_malloc_hook(
    const volatile void*, std::size_t)
{
    ++requests;
}

using namespace configmgr;
using css::uno::Any;
using css::uno::Reference;
using css::uno::Sequence;
using css::uno::UNO_QUERY_THROW;
using css::beans::XMultiPropertySet;

static std::size_t properties()
{
    std::size_t live = 0;
    for (auto page : Pages251<PropertyNode>::pool().index) live += page->used;
    return live;
}

struct Collection {
    rtl::Reference<RootAccess> root;
    Sequence<OUString> names;
    std::map<OUString, Sequence<Any>> saved;

    Reference<XMultiPropertySet> open(OUString const& key) {
        Reference<css::container::XNameAccess> child;
        assert(root->getByName(key) >>= child);
        return Reference<XMultiPropertySet>(child, UNO_QUERY_THROW);
    }
    void scan(int expected) {
        auto keys = root->getElementNames();
        assert(keys.getLength() == expected);
        for (auto const& key : keys) {
            auto values = open(key)->getPropertyValues(names);
            assert(values.getLength() == names.getLength());
            // Retain an independent snapshot for the mutation test.
            // Sharing mode compares the actual cache implementations.
            if (names.getLength() == 4)
                assert(saved.emplace(key, Sequence<Any>(values.getConstArray(), 4)).second);
            else
                assert(saved.emplace(key, values).second);
            // A caller may still write into the returned UNO sequence.
            values.getArray()[names.getLength()-1] <<= sal_Int32(-1);
        }
    }
    void repeat() {
        for (auto const& [key, values] : saved)
            assert(open(key)->getPropertyValues(names) == values);
    }
    void expand() {
        auto reversed = names;
        std::swap(reversed.getArray()[0], reversed.getArray()[1]);
        for (auto const& [key, values] : saved) {
            auto item = open(key);
            auto other = item->getPropertyValues(reversed);
            assert(other[0] == values[1] && other[1] == values[0]);
            assert(item->getPropertyValues(names) == values);
            auto ui = item->getPropertyValues({u"UIName"_ustr});
            assert(ui.getLength() == 1);
            assert(ui == item->getPropertyValues({u"UIName"_ustr}));
        }
    }
};

class MissingProvider final : public cppu::WeakImplHelper<css::lang::XMultiComponentFactory> {
public:
    unsigned calls = 0;
    Reference<css::uno::XInterface> SAL_CALL createInstanceWithContext(
        OUString const& name, Reference<css::uno::XComponentContext> const&) override {
        assert(name == u"test.missing");
        ++calls;
        return {};
    }
    Reference<css::uno::XInterface> SAL_CALL createInstanceWithArgumentsAndContext(
        OUString const&, Sequence<Any> const&, Reference<css::uno::XComponentContext> const&) override {
        std::abort();
    }
    Sequence<OUString> SAL_CALL getAvailableServiceNames() override { std::abort(); }
};

#ifdef SST251_CHECK_ACCESS
#include "check-config-access251.inc"
#endif

#ifdef SST251_COMPARE_VALUES
#include "check-default-values251.inc"
#endif
#ifdef SST251_CONTROLLERS
#include "check-controller-records251.inc"
#endif
int main(int argc, char**)
try {
    rtl::Reference<MissingProvider> missing(new MissingProvider);
    cppu::ContextEntry_Init entry(u"/singletons/com.sun.star.lang.theServiceManager"_ustr,
        Any(Reference<css::lang::XMultiComponentFactory>(missing.get())));
    auto context = cppu::createComponentContext(&entry, 1);
    assert(context.is());
    Components components(context);
#ifdef SST251_CONTROLLERS
    return checkControllers251(components,argc>1);
#endif
    Collection filters{new RootAccess(components,
        u"/org.openoffice.TypeDetection.Filter/Filters"_ustr, u"en-US"_ustr, true),
        {u"Type"_ustr, u"FilterService"_ustr, u"DocumentService"_ustr, u"Flags"_ustr}, {}};
    Collection types{new RootAccess(components,
        u"/org.openoffice.TypeDetection.Types/Types"_ustr, u"en-US"_ustr, false),
        {u"PreferredFilter"_ustr, u"DetectService"_ustr, u"URLPattern"_ustr,
         u"Extensions"_ustr, u"Preferred"_ustr, u"ClipboardFormat"_ustr}, {}};
#ifdef SST251_COMPARE_VALUES
    checkRecords251(filters, 243);
    checkRecords251(types, 185);
    return std::fflush(stdout) || std::ferror(stdout);
#endif
    if (argc == 3) {
        auto writer = filters.open(u"writer8"_ustr);
        for (int i = 0; i != 2; ++i) {
            try {
                writer->getPropertyValues(filters.names);
                return 4;
            } catch (css::uno::RuntimeException const& e) {
                assert(e.Message == u"invalid registry field index");
            }
        }
        assert(filters.open(u"calc8"_ustr)->getPropertyValues(filters.names).getLength() == 4);
        std::puts("invalid field rejected twice and unrelated filter readable");
        return 0;
    }
    if (argc == 2) {
        assert(context->getServiceManager().get() == missing.get());
        auto writer = filters.open(u"writer8"_ustr);
        auto projected = writer->getPropertyValues(filters.names);
        assert(projected[0] == Any(u"layer-value"_ustr));
        assert(writer->getPropertyValues(filters.names) == projected);
        assert(missing->calls == 0);
        // Writer's optional property and Calc's required property use
        // the same unavailable service. Components must cache the miss.
        auto calc = filters.open(u"calc8"_ustr);
        auto standard = calc->getPropertyValues(filters.names);
        assert(missing->calls == 1);
        assert(calc->getPropertyValues(filters.names) == standard);
        writer->getPropertyValues({u"TemplateName"_ustr});
        assert(missing->calls == 1);
        auto draw = filters.open(u"draw8"_ustr);
        for (unsigned i = 0; i < 2; ++i) {
            try {
                draw->getPropertyValues(filters.names);
                return 3;
            } catch (css::uno::RuntimeException const& e) {
                assert(e.Message.startsWith("bad external value descriptor"));
            }
        }
        assert(writer->getPropertyValues(filters.names) == projected);
        std::puts("override, missing provider, repeated error and unrelated reads passed");
        return 0;
    }
#ifdef SST251_CHECK_ACCESS
    if (argc == 4) return checkAccess251(components, filters, types, *missing);
#endif
    auto base = properties();
    auto initialRequests = requests;
    auto heap = __sanitizer_get_current_allocated_bytes();
    auto begin = std::clock();
    auto startRequests = requests;
    filters.scan(243);
    auto afterFilters = properties();
    types.scan(185);
    auto afterTypes = properties();
    auto scanRequests = requests - startRequests;
    auto elapsed = std::clock() - begin;
    auto loaded = __sanitizer_get_current_allocated_bytes();
    filters.repeat();
    types.repeat();
#ifdef SST251_SECOND_READER
    // The second scan admits type rows. The third must reuse all of them.
    types.repeat();
#endif
    assert(properties() == afterTypes);
    auto repeated = __sanitizer_get_current_allocated_bytes();
    std::printf("discovery requests %u CPU ticks %ld/%ld\n", scanRequests,
                long(elapsed), long(CLOCKS_PER_SEC));
    std::printf("native allocated bytes %zu %zu %zu\n", heap, loaded, repeated);
    std::printf("live properties %zu %zu %zu ", base, afterFilters, afterTypes);
    auto changed = filters.open(u"writer8"_ustr);
    auto original = filters.saved.at(u"writer8"_ustr);
    assert(changed->getPropertyValues({u"UIName"_ustr})[0] == Any(u"ODF Text Document"_ustr));
    assert(changed->getPropertyValues(filters.names) == original);
    changed->setPropertyValues({u"Type"_ustr}, {Any(u"private-test-type"_ustr)});
    assert(changed->getPropertyValues(filters.names)[0] == Any(u"private-test-type"_ustr));
    assert(filters.root->hasPendingChanges());
    filters.root->commitChanges();
    assert(!filters.root->hasPendingChanges());
    assert(filters.open(u"writer8"_ustr)->getPropertyValues(filters.names)[0]
           == Any(u"private-test-type"_ustr));
    filters.saved.at(u"writer8"_ustr).getArray()[0] <<= u"private-test-type"_ustr;
    assert(filters.saved.size() == 243 && types.saved.size() == 185);
    filters.expand();
    types.expand();
    filters.repeat();
    types.repeat();
#ifdef SST251_SECOND_READER
    // The second scan admits type rows. The third must reuse all of them.
    types.repeat();
#endif
    auto expanded = __sanitizer_get_current_allocated_bytes();
    std::printf("%zu\n", properties());
    std::printf("group storage initial requests %u expanded bytes %zu group bytes %zu\n",
                initialRequests, expanded, sizeof(GroupNode));
    try {
        changed->getPropertyValues({u"NotAProperty"_ustr});
        return 2;
    } catch (css::uno::RuntimeException const&) {}
    return 0;
} catch (css::uno::Exception const& e) {
    std::fprintf(stderr, "UNO error %s\n", e.Message.toUtf8().getStr());
    return 1;
}
