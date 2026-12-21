// SPDX-License-Identifier: MPL-2.0
// Private to the framework. The configuration snapshot outlives this plan
// only while a child manager has yet to receive its first activation.
bool menuRead251(const Reference<XIndexAccess>&, sal_Int32, OUString&,
                 Reference<XIndexAccess>&, OUString&, sal_Int16&, bool&);
Reference<XIndexAccess> menuSnapshot251(const Reference<XIndexAccess>&, sal_uInt16);
sal_uInt16 menuFirst251(const Reference<XIndexAccess>&);
void menuExclude251(const Reference<XIndexAccess>&, sal_Int32);

namespace {
bool includeRow251(const OUString& aCommandURL, const OUString& rModuleIdentifier)
{
    if (!aCommandURL.isEmpty()
        && vcl::CommandInfoProvider::IsExperimental(aCommandURL, rModuleIdentifier)
        && !officecfg::Office::Common::Misc::ExperimentalMode::get())
        return false;
    return aCommandURL != ".uno:SafeMode"
        || officecfg::Office::Common::Misc::OfferSafeMode::get();
}

// Assign the same depth-first IDs as FillMenu, including separators.
// Filtering is frozen now. A later change to experimental mode cannot
// silently shift IDs into a neighbouring cascade.
sal_uInt16 reserveRows251(const Reference<XIndexAccess>& rows, const OUString& module,
                          sal_uInt16 first)
{
    auto next = first;
    std::vector<sal_Int32> excluded;
    const auto count = rows->getCount();
    for (sal_Int32 i = 0; i < count; ++i)
    {
        OUString command, label;
        Reference<XIndexAccess> child;
        sal_Int16 style = 0;
        bool separator = false;
        if (!menuRead251(rows, i, command, child, label, style, separator))
            throw css::uno::RuntimeException(u"Invalid frozen menu descriptor"_ustr);
        if (!includeRow251(command, module))
        {
            excluded.push_back(i);
            continue;
        }
        if (next == SAL_MAX_UINT16)
            throw css::uno::RuntimeException(u"Menu command ID overflow"_ustr);
        ++next;
        if (child.is())
            next = reserveRows251(child, module, next);
    }
    for (auto i = excluded.rbegin(); i != excluded.rend(); ++i)
        menuExclude251(rows, *i);
    return next;
}

void traceRows251(const char* step, sal_uInt16 first, sal_uInt16 next)
{
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "menurows251 %s first=%u next=%u\n", step,
                     unsigned(first), unsigned(next));
}
}

bool MenuPlan251::reserve(sal_uInt16& next, const Reference<XIndexAccess>& rows,
                          const OUString& module, const OUString& cmd)
{
    // The help menu can receive additional entries from the frame.
    // The tools and window menus may also be populated before activation.
    if (cmd == aCmdHelpMenu || cmd == aSpecialWindowCommand ||
        (cmd == aCmdToolsMenu && AddonMenuManager::HasAddonMenuElements()))
        return false;
    auto snapshot = menuSnapshot251(rows, next);
    if (!snapshot.is())
        return false; // An arbitrary UNO model needs its full property list.
    const sal_uInt16 last = reserveRows251(snapshot, module, next);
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
