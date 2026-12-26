// SPDX-License-Identifier: MPL-2.0
// Private to the framework. The configuration snapshot outlives this plan
// only while a child manager has yet to receive its first activation.
bool menuRead251(const Reference<XIndexAccess>&, sal_Int32, OUString&,
                 Reference<XIndexAccess>&, OUString&, sal_Int16&, bool&);
Reference<XIndexAccess> menuSnapshot251(const Reference<XIndexAccess>&, sal_uInt16);
sal_uInt16 menuFirst251(const Reference<XIndexAccess>&);
sal_uInt16 menuReserve251(const Reference<XIndexAccess>&, const OUString&, sal_uInt16,
                          css::uno::Reference<css::uno::XInterface>&,
                          bool (*)(const OUString&, const OUString&, css::uno::Reference<css::uno::XInterface>&));
bool menuExperimental251(const OUString&, const OUString&, css::uno::Reference<css::uno::XInterface>&);

namespace {
bool includeRow251(const OUString& aCommandURL, const OUString& rModuleIdentifier,
                   css::uno::Reference<css::uno::XInterface>& policy)
{
    if (!aCommandURL.isEmpty()
        && menuExperimental251(aCommandURL, rModuleIdentifier, policy)
        && !officecfg::Office::Common::Misc::ExperimentalMode::get())
        return false;
    return aCommandURL != ".uno:SafeMode"
        || officecfg::Office::Common::Misc::OfferSafeMode::get();
}

// Assign the same depth-first IDs as FillMenu, including separators.
// Filtering is frozen now. A later change to experimental mode cannot
// silently shift IDs into a neighbouring cascade.
sal_uInt16 reserveRows251(const Reference<XIndexAccess>& rows, const OUString& module,
                          sal_uInt16 first, css::uno::Reference<css::uno::XInterface>& policy)
{
    return menuReserve251(rows, module, first, policy,
        [](const OUString& cmd, const OUString& id, css::uno::Reference<css::uno::XInterface>& state) {
            return includeRow251(cmd, id, state);
        });
}

void traceRows251(const char* step, sal_uInt16 first, sal_uInt16 next)
{
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "menurows251 %s first=%u next=%u\n", step,
                     unsigned(first), unsigned(next));
}
}

bool MenuPlan251::reserve(sal_uInt16& next, const Reference<XIndexAccess>& rows,
                          const OUString& module, const OUString& cmd,
                          css::uno::Reference<css::uno::XInterface>* sharedPolicy)
{
    // The help menu can receive additional entries from the frame.
    // The tools and window menus may also be populated before activation.
    if (cmd == aCmdHelpMenu || cmd == aSpecialWindowCommand ||
        (cmd == aCmdToolsMenu && AddonMenuManager::HasAddonMenuElements()))
        return false;
    auto snapshot = menuSnapshot251(rows, next);
    if (!snapshot.is())
        return false; // An arbitrary UNO model needs its full property list.
    // A descriptor can override its parent's module. Only siblings
    // from the same module may share the fill-local command provider.
    css::uno::Reference<css::uno::XInterface> local;
    const sal_uInt16 last = reserveRows251(snapshot, module, next,
                                           sharedPolicy ? *sharedPolicy : local);
    pending.push_back(snapshot);
    traceRows251("reserve", next, last);
    next = last;
    return true;
}

Reference<XIndexAccess> MenuPlan251::take(sal_uInt16 parent)
{
    for (auto& item : pending)
        if (item.is() && menuFirst251(item) == parent + 1)
            return std::move(item);
    return {};
}

void MenuPlan251::open(Menu* menu, const OUString& module,
                       const Reference<XIndexAccess>& rows,
                       const Reference<XDispatchProvider>& provider)
{
    sal_uInt16 first = menuFirst251(rows);
    if (!first || menu->GetItemCount() != 0)
        throw css::uno::RuntimeException(u"Unexpected menu activation state"_ustr);
    sal_uInt16 next = first;
    fill(next, menu, module, rows, provider, nullptr, true);
    traceRows251("open", first, next);
}
