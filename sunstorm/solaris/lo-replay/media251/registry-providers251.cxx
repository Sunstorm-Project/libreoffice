#include <sal/config.h>
#include <rtl/ustring.hxx>

#if defined(SST_REGISTRY_API)
#include <osl/module.hxx>
#include <registry/registry.hxx>
#include <com/sun/star/uno/DeploymentException.hpp>

namespace {
void registryAnchor251() {}
}

extern "C" SAL_DLLPRIVATE Registry_Api* REGISTRY_CALLTYPE __wrap_initRegistry_Api()
{
    static auto const init = [] {
        osl::Module module;
        if (!module.loadRelative(registryAnchor251, "libreglo.so", SAL_LOADMODULE_NOW))
            throw css::uno::DeploymentException(u"Cannot load libreglo.so for legacy registry"_ustr);
        auto fn = reinterpret_cast<decltype(&initRegistry_Api)>(
            module.getFunctionSymbol("initRegistry_Api"));
        if (!fn)
            throw css::uno::DeploymentException(u"Missing initRegistry_Api in libreglo.so"_ustr);
        module.release();
        return fn;
    }();
    return init();
}
#elif defined(SST_SOURCE_IDL)
#include "sourcefileprovider.hxx"
#include "sourcetreeprovider.hxx"

extern "C" SAL_DLLPUBLIC_EXPORT unoidl::Provider* sst_idl_v1(
    unoidl::Manager& manager, const OUString& uri, bool tree)
{
    if (tree)
        return new unoidl::detail::SourceTreeProvider(manager, uri);
    return new unoidl::detail::SourceFileProvider(&manager, uri);
}
#elif defined(SST_LEGACY_IDL)
#include "legacyprovider.hxx"

extern "C" SAL_DLLPUBLIC_EXPORT unoidl::Provider* sst_legacy_v1(
    unoidl::Manager& manager, const OUString& uri, bool)
{
    return new unoidl::detail::LegacyProvider(manager, uri);
}
#else
#error Choose a registry provider
#endif
