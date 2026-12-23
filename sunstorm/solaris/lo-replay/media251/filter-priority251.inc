// SPDX-License-Identifier: MPL-2.0
static void prioritize251(FlatDetection& candidates)
{
    for (auto& candidate : candidates)
        candidate.rank251 = static_cast<sal_uInt8>(getFlatTypeRank(candidate.sType));
    std::sort(candidates.begin(), candidates.end(), SortByPriority());
}

static bool filterCandidates251(const OUString& selected, FlatDetection& candidates)
{
    try
    {
        auto& cache = GetTheFilterCache();
        cache.loadDiscovery251();
        cache.collectTypes251(selected, candidates);
    }
    catch (const container::NoSuchElementException&)
    {
        return false;
    }
    std::sort(candidates.begin(), candidates.end(), SortByType());
    candidates.erase(std::unique(candidates.begin(), candidates.end(), EqualByType()), candidates.end());
    return true;
}

// All URL matches declined. The descriptor may now contain a detector's
// proposed type. Preserve the original absence of preselection and never
// call a detector for the same type twice.
static void remainingCandidates251(FlatDetection& tried)
{
    FlatDetection rest;
    if (!filterCandidates251(OUString(), rest))
    {
        tried.clear();
        return;
    }
    rest.erase(std::remove_if(rest.begin(), rest.end(), [&](const auto& entry) {
        return std::find_if(tried.begin(), tried.end(), FindByType(entry.sType)) != tried.end();
    }), rest.end());
    prioritize251(rest);
    tried.swap(rest);
}
