// SPDX-License-Identifier: MPL-2.0
// Snapshot the names first. A module lookup can re-enter configuration,
// so no filter iterator or pointer into a row may cross that call.
void FilterCache::collectTypes251(const OUString& selected, FlatDetection& types)
{
    auto names = getItemNames(E_FILTER);
    types.reserve(names.size());
    std::vector<std::pair<OUString, bool>> modules;
    for (const auto& name : names)
    {
        try
        {
            OUString service, type;
            {
                osl::MutexGuard lock(m_aMutex);
                const auto& row = impl_lookup251(E_FILTER, name);
                row.getValue(PROPNAME_DOCUMENTSERVICE) >>= service;
                row.getValue(PROPNAME_TYPE) >>= type;
            }
            // Only the result of a successful query is shared, and only
            // for this descriptor. The help filter has its usual exemption.
            if (name != "writer_web_HTML_help")
            {
                auto found = std::find_if(modules.begin(), modules.end(),
                    [&](const auto& item) { return item.first == service; });
                if (found == modules.end())
                {
                    bool installed = impl_isModuleInstalled(service);
                    modules.emplace_back(service, installed);
                    if (!installed)
                        continue;
                }
                else if (!found->second)
                    continue;
            }
            if (!type.isEmpty())
            {
                auto& candidate = types.emplace_back();
                candidate.sType = std::move(type);
                candidate.bPreselectedByDocumentService = !selected.isEmpty() && service == selected;
            }
        }
        catch (const css::container::NoSuchElementException&)
        {
            // The filter was removed after the name snapshot.
        }
    }
}

void FilterCache::typePatterns251(const OUString& type, css::uno::Any& extensions,
                                 css::uno::Any& patterns)
{
    osl::MutexGuard lock(m_aMutex);
    const auto& row = impl_getItem(E_TYPE, type);
    extensions = row.getValue(PROPNAME_EXTENSIONS);
    patterns = row.getValue(PROPNAME_URLPATTERN);
}
