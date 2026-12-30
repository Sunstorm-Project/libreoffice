// SPDX-License-Identifier: MPL-2.0
// Keep libstdc++'s newly outlined URL map clear() private on the SPARC ABI.
// The filter rebuild compares the complete dynamic symbol set to its control.
#if defined(__sparc__) && defined(__GNUC__)
asm(".hidden _ZNSt10_HashtableIN3rtl8OUStringESt4pairIKS1_St6vectorIS1_SaIS1_EEESaIS7_"
    "ENSt8__detail10_Select1stESt8equal_toIS1_ESt4hashIS1_ENS9_18_Mod_range_hashing"
    "ENS9_20_Default_ranged_hashENS9_20_Prime_rehash_policyENS9_17_Hashtable_traitsILb1ELb0ELb1EEEE5clearEv");
#endif

// A presence query needs neither the ordered directory nor any properties.
// The metadata pass includes legacy registrations. Edits on private copies
// still use BaseContainer's working cache instead of this provider.
bool FilterCache::hasType251(const OUString* name)
{
    osl::MutexGuard lock(m_aMutex);
    load(E_CONTAINS_METADATA251);
    if (name ? m_lTypes.find(*name) != m_lTypes.end() : !m_lTypes.empty())
        return true;
    css::uno::Reference<css::container::XNameAccess> root(
        impl_openConfig(E_PROVIDER_TYPES), css::uno::UNO_QUERY_THROW);
    try
    {
        css::uno::Reference<css::container::XNameAccess> types(
            root->getByName(CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
        if (m_lTypes.empty() && !types->hasElements())
            throw css::uno::Exception(u"The list of types is empty."_ustr, nullptr);
        return !name || types->hasByName(*name);
    }
    catch (const css::uno::Exception& ex)
    {
        throw css::document::CorruptedFilterConfigurationException(
            "filter configuration, caught: " + ex.Message, nullptr, ex.Message);
    }
}

// Keep provider insertion order even if one type is opened before URL
// detection. A directory entry without a payload is a name, not a descriptor.
void FilterCache::loadTypeNames251()
{
    osl::MutexGuard lock(m_aMutex);
    if (m_eFillState & (E_CONTAINS_STANDARD | E_TYPE_NAMES251))
        return;
    load(E_CONTAINS_METADATA251);
    if (!m_lTypes.empty())
    {
        // Merge current registrations over legacy ones in the original order.
        load(E_CONTAINS_STANDARD);
        return;
    }
    css::uno::Reference<css::container::XNameAccess> root(
        impl_openConfig(E_PROVIDER_TYPES), css::uno::UNO_QUERY_THROW);
    CacheItemList directory;
    try
    {
        css::uno::Reference<css::container::XNameAccess> types(
            root->getByName(CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
        for (const auto& name : types->getElementNames())
            directory.try_emplace(name);
        if (directory.empty())
            throw css::uno::Exception(u"The list of types is empty."_ustr, nullptr);
    }
    catch (const css::uno::Exception& ex)
    {
        throw css::document::CorruptedFilterConfigurationException(
            "filter configuration, caught: " + ex.Message, nullptr, ex.Message);
    }
    if (m_eFillState & (E_CONTAINS_STANDARD | E_TYPE_NAMES251))
        return;
    if (!m_lTypes.empty())
    {
        load(E_CONTAINS_STANDARD);
        return;
    }
    m_lTypes.swap(directory);
    m_eFillState = static_cast<EFillState>(m_eFillState | E_TYPE_NAMES251);
}

void FilterCache::loadURL251(const OUString& main)
{
    osl::MutexGuard lock(m_aMutex);
    loadTypeNames251();
    if (m_eFillState & E_CONTAINS_STANDARD)
    {
        if (m_typesChanged251)
            impl_validateAndOptimize();
        return;
    }
    if (m_eFillState & E_URL_INDEX251)
        return;
    // File > New has no extension. Preserve every live wildcard and
    // explicitly registered empty suffix, including custom precedence.
    // Never answer an arbitrary suffix predicate from this partial view.
    const bool factory = @FACTORY251@;
    if (factory && (m_eFillState & E_FACTORY_URL251))
        return;
    css::uno::Reference<css::container::XNameAccess> root(
        impl_openConfig(E_PROVIDER_TYPES), css::uno::UNO_QUERY_THROW);
    // No iterator across a provider call. Build both indexes off to the
    // side so failed reads can be retried without partial registrations.
    const auto names = getItemNames(E_TYPE);
    ExtensionIndex251 extensions;
    CacheItemRegistration patterns;
    const css::uno::Sequence<OUString> keys{
        PROPNAME_URLPATTERN, PROPNAME_EXTENSIONS, PROPNAME_PREFERRED};
    const auto generation = m_typeRevision251;
    try
    {
        css::uno::Reference<css::container::XNameAccess> types(
            root->getByName(CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
        for (const auto& name : names)
        {
            css::uno::Reference<css::beans::XMultiPropertySet> item(
                types->getByName(name), css::uno::UNO_QUERY_THROW);
            const auto values = item->getPropertyValues(keys);
            if (values.getLength() != 3)
                throw css::uno::RuntimeException(u"Bad type registration for "_ustr + name);
            css::uno::Sequence<OUString> urls, suffixes;
            bool preferred = false;
            values[0] >>= urls;
            values[1] >>= suffixes;
            values[2] >>= preferred;
            registerURL251(extensions, patterns, name, suffixes, urls, preferred, names.size(), factory);
        }
    }
    catch (const css::uno::Exception& ex)
    {
        throw css::document::CorruptedFilterConfigurationException(
            "filter configuration, caught: " + ex.Message, nullptr, ex.Message);
    }
    if (m_eFillState & (E_CONTAINS_STANDARD | E_URL_INDEX251))
        return;
    if (generation != m_typeRevision251)
        throw css::uno::RuntimeException(u"Type registrations changed during URL discovery"_ustr);
    m_lExtensions2Types = std::move(extensions);
    m_lURLPattern2Types.swap(patterns);
    m_eFillState = static_cast<EFillState>((m_eFillState & ~E_FACTORY_URL251)
        | (factory ? E_FACTORY_URL251 : E_URL_INDEX251));
}

// SfxFilterMatcher asks for one MIME type, clipboard format or extension. Preserve
// directory order and UNO subset semantics, including multi-value requests.
// Never publish a partially enumerated result across a provider callback.
bool FilterCache::matchTypeField251(const css::beans::NamedValue& prop,
                                    std::vector<OUString>& keys)
{
    if (prop.Name != PROPNAME_EXTENSIONS && prop.Name != PROPNAME_CLIPBOARDFORMAT
        && prop.Name != PROPNAME_MEDIATYPE)
        return false;
    osl::MutexGuard lock(m_aMutex);
    loadTypeNames251();
    if (m_eFillState & E_CONTAINS_STANDARD)
        return false; // Preserve standard and legacy directory merge rules.

    if (prop.Name == PROPNAME_EXTENSIONS && (m_eFillState & E_URL_INDEX251))
    {
        css::uno::Sequence<OUString> requested;
        if ((prop.Value >>= requested) && requested.hasElements())
        {
            std::vector<OUString> matches;
            m_lExtensions2Types.subset(requested, matches);
            keys.swap(matches);
            return true;
        }
    }
    const auto revision = m_typeRevision251;
    auto names = getItemNames(E_TYPE);
    const css::uno::Sequence<OUString> field{prop.Name};
    std::vector<OUString> hits;
    css::uno::Reference<css::container::XNameAccess> root(
        impl_openConfig(E_PROVIDER_TYPES), css::uno::UNO_QUERY_THROW);
    try
    {
        css::uno::Reference<css::container::XNameAccess> types(
            root->getByName(CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
        for (const auto& name : names)
        {
            {
                auto row = m_lTypes.find(name);
                if (row != m_lTypes.end() && !row->second.pendingType251())
                {
                    // Standard rows lack MediaType until their optional fields load.
                    if (const auto* current = row->second.lookup(prop.Name))
                    {
                        if (StoredItem251::matchesValue251(prop.Value, *current))
                            hits.push_back(name);
                        continue;
                    }
                }
            }
            css::uno::Reference<css::beans::XMultiPropertySet> item(
                types->getByName(name), css::uno::UNO_QUERY_THROW);
            const auto value = item->getPropertyValues(field);
            if (value.getLength() != 1)
                throw css::uno::RuntimeException(u"Bad type registration for "_ustr + name);
            if (StoredItem251::matchesValue251(prop.Value, value[0]))
                hits.push_back(name);
        }
    }
    catch (const css::uno::Exception& ex)
    {
        throw css::document::CorruptedFilterConfigurationException(
            "filter configuration, caught: " + ex.Message, nullptr, ex.Message);
    }
    if (revision != m_typeRevision251)
        throw css::uno::RuntimeException(u"Type registrations changed during matching"_ustr);
    keys.swap(hits);
    return true;
}
