// SPDX-License-Identifier: MPL-2.0
// Host-only. Use the complete manager and shared-library loader with inert providers.
#include <cassert>
#include <cstdio>
#include <filesystem>
#include <set>
#include <string>
#include <com/sun/star/loader/CannotActivateFactoryException.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>
#include <cppuhelper/implbase.hxx>
#include <rtl/bootstrap.hxx>
#include "servicemanager.hxx"

namespace {
using namespace css::uno;
struct Case { const char *library, *implementation, *request, *symbol; bool single; };
constexpr Case cases[] = {
#include "load-cases.hxx"
};
#include "load-counts.hxx"
int attempts, calls, alive;
std::string invoked;
OUString directory;

class Context final : public cppu::WeakImplHelper<XComponentContext> {
    Any SAL_CALL getValueByName(OUString const&) override { return {}; }
    Reference<css::lang::XMultiComponentFactory> SAL_CALL getServiceManager() override {
        return {};
    }
};
class Object final : public cppu::OWeakObject {
public:
    Object() { ++alive; }
    ~Object() override { --alive; }
};
}

extern "C" oslModule __real_osl_loadModule(rtl_uString*, sal_Int32);
extern "C" oslModule __wrap_osl_loadModule(rtl_uString* name, sal_Int32 flags) {
    OUString path(name);
    if (path.startsWith(OUString(directory + "/"))) ++attempts;
    return __real_osl_loadModule(name,flags);
}
extern "C" XInterface* instance251(const char* symbol, XComponentContext* context,
                                  Sequence<Any> const& arguments) {
    assert(context && !arguments.hasElements());
    invoked = symbol;
    ++calls;
    auto* result = new Object;
    result->acquire();
    return result;
}

int main(int argc, char** argv) {
    assert(argc==5);
    directory = OUString::fromUtf8(argv[1]);
    rtl::Bootstrap::set(u"LO_LIB_DIR"_ustr,directory);
    rtl::Reference<cppuhelper::ServiceManager> manager(new cppuhelper::ServiceManager);
    Reference<XComponentContext> context(new Context);
    manager->setContext(context);
    manager->init(OUString(OUString::fromUtf8(argv[2])+" "+OUString::fromUtf8(argv[3])));
    Reference<css::lang::XMultiComponentFactory> factory(manager.get());
    assert(factory->getAvailableServiceNames().hasElements());
    assert(!factory->createInstanceWithContext(u"invalid.absent251"_ustr,context).is());
    assert(!attempts && !calls && !alive);
    int retained = 0;
    std::set<std::string> seen;
    for (std::size_t j=0; j<std::size(cases); ++j) {
        const auto& item = cases[std::size(cases)-1-j];
        auto name = OUString::fromUtf8(item.request);
        auto create = [&] { return factory->createInstanceWithContext(name,context); };
        int prior = calls;
        if (seen.insert(item.library).second) {
            // Test the same registration after a failed load, without
            // replacing the manager, the catalog or the component context.
            auto path = std::filesystem::path("providers")/item.library;
            auto missing = path.string()+".missing";
            std::filesystem::rename(path,missing);
            int before = attempts;
            bool failure = false;
            try { create(); }
            catch (const css::loader::CannotActivateFactoryException& e) {
                failure = e.Message.indexOf(OUString::fromUtf8(item.library)) >= 0;
            }
            std::filesystem::rename(missing,path);
            assert(failure && attempts==before+1 && calls==prior);
        }
        auto instance = create();
        assert(instance.is() && calls==prior+1 && invoked==item.symbol);
        int loaded = attempts;
        // Cross the service / implementation boundary on the repeated call.
        name = OUString::fromUtf8(item.implementation);
        auto repeat = create();
        assert(repeat.is() && attempts==loaded && invoked==item.symbol);
        assert((instance==repeat)==item.single && calls==prior+(item.single ? 1 : 2));
        instance.clear();
        repeat.clear();
        retained += item.single;
        assert(alive==retained);
    }
    assert(seen.size()==modules251);
    auto successful = attempts-modules251;
    std::printf("%s %zu implementations, %d module loads, %d explicit failures, %d calls, %d singleton objects\n",
                argv[4],std::size(cases),successful,modules251,calls,alive);
    assert(successful==(std::string(argv[4])=="trial" ? modules251 : groups251));
    Reference<css::lang::XComponent>(factory,UNO_QUERY_THROW)->dispose();
    factory.clear();
    manager.clear();
    assert(!alive);
}
