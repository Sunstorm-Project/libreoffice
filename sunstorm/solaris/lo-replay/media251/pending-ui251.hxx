// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <com/sun/star/document/XStorageBasedDocument.hpp>
#include <com/sun/star/ui/XUIConfigurationManager2.hpp>
#include <com/sun/star/ui/XUIConfigurationStorage.hpp>
#include <com/sun/star/ui/XAcceleratorConfiguration.hpp>
#include <cppuhelper/weakref.hxx>
#include <vcl/svapp.hxx>
#include <optional>

namespace framework
{
using Document251 = css::uno::Reference<css::document::XStorageBasedDocument>;
using Parent251 = css::uno::Reference<css::ui::XUIConfigurationStorage>;

// Only the built-in, empty document manager participates. Third-party
// implementations must receive their ordinary setStorage call.
SAL_DLLPRIVATE bool deferUI251(const css::uno::Reference<css::ui::XUIConfigurationManager2>&,
                              const Document251&);
SAL_DLLPRIVATE bool pendingUI251(const css::uno::Reference<css::ui::XUIConfigurationManager2>&);
SAL_DLLPRIVATE void deferKeys251(const css::uno::Reference<css::ui::XAcceleratorConfiguration>&,
                                const Parent251&);

// The parent owns its children. Keep only a weak link back while the root
// is missing. setStorage, including an explicit detach, cancels the link.
class PendingUI251
{
    std::optional<css::uno::WeakReference<css::ui::XUIConfigurationStorage>> parent;
public:
    void bind(const Parent251& owner)
    {
        if (owner.is())
            parent.emplace(owner);
    }
    void clear() { parent.reset(); }
    void ensure() const
    {
        SolarMutexGuard guard;
        if (!parent)
            return;
        Parent251 owner = *parent;
        // hasStorage synchronously attaches both cached children.
        if (!owner.is() || !owner->hasStorage() || parent)
            throw css::uno::RuntimeException(u"Cannot bind document UI storage"_ustr);
    }
};
}
