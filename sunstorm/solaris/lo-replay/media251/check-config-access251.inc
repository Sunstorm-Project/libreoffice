// SPDX-License-Identifier: MPL-2.0
#include "check-config-listeners251.inc"
#include "check-config-paths251.inc"

// Run against both complete providers and compare the ordered UTF-8 keys.
static int checkAccess251(Components& components, Collection& filters, Collection& types,
                          MissingProvider& missing)
{
    if (std::getenv("SST251_CHECK_OBSERVERS")) {
        checkObservers251(components);
        assert(!missing.calls);
        return 0;
    }
    auto enumerate = [](RootAccess& root, sal_Int32 count) {
        auto keys = root.getElementNames();
        assert(keys.getLength() == count && root.hasElements() == (count != 0));
        for (auto const& key : keys) assert(root.hasByName(key));
        assert(!root.hasByName(u"not registered 251"_ustr));
        return keys;
    };
    auto report = [](Sequence<OUString> const& keys) {
        for (auto const& key : keys) {
            auto bytes = key.toUtf8();
            std::printf("%d %s\n", bytes.getLength(), bytes.getStr());
        }
    };
    for (auto* group : { &filters, &types }) {
        auto& root = *group->root;
        const int n = group == &filters ? 243 : 185;
        auto first = enumerate(root,n);
        auto calls = requests;
        for (int i = 0; i < 10; ++i) assert(enumerate(root,n) == first);
        std::fprintf(stderr, "enumerate %d requests %u\n", n, requests-calls);
        if (std::getenv("SST251_READ_ONLY_CHECK")) assert(requests-calls == 10);
        report(first);
    }

    rtl::Reference<RootAccess> jobs(new RootAccess(components,
        u"/org.openoffice.Office.Jobs/Jobs"_ustr, u"en-US"_ustr, true));
    report(enumerate(*jobs,1));
    jobs->removeByName(u"org.libreoffice.PresenterScreen"_ustr);
    enumerate(*jobs,0);
    jobs->insertByName(u"Temporary"_ustr, Any(jobs->createInstance()));
    report(enumerate(*jobs,1));
    jobs->removeByName(u"Temporary"_ustr);
    enumerate(*jobs,0);
    jobs->commitChanges();
    assert(!jobs->hasPendingChanges());
    enumerate(*jobs,0);

    {
        rtl::Reference<RootAccess> all(new RootAccess(components,
            u"/org.openoffice.TypeDetection.Filter/Filters"_ustr, u"*"_ustr, false));
        Reference<css::container::XNameAccess> writer, labels;
        assert(all->getByName(u"writer8"_ustr) >>= writer);
        assert(writer->getByName(u"UIName"_ustr) >>= labels);
        assert(labels->hasByName(u"en-US"_ustr) && labels->hasByName(u"*en-US"_ustr));
        assert(labels->getByName(u"*en-US"_ustr) == Any(u"ODF Text Document"_ustr));
        report(labels->getElementNames());
    }
    auto& root = *filters.root;
    auto name = u"Test Access 251"_ustr;
    auto renamed = u"Renamed Access 251"_ustr;
    auto entry = root.createInstance();
    root.insertByName(name, Any(entry));
    assert(root.hasByName(name));
    report(enumerate(root,244));
    Reference<css::container::XNamed> named(entry, UNO_QUERY_THROW);
    named->setName(renamed);
    assert(!root.hasByName(name) && root.hasByName(renamed));
    report(enumerate(root,244));
    root.removeByName(renamed);
    assert(!root.hasByName(renamed));
    report(enumerate(root,243));
    root.removeByName(u"writer8"_ustr);
    assert(!root.hasByName(u"writer8"_ustr));
    report(enumerate(root,242));
    root.commitChanges();
    assert(!root.hasPendingChanges() && !root.hasByName(u"writer8"_ustr));
    report(enumerate(root,242));

    rtl::Reference<RootAccess> drawing(new RootAccess(components,
        u"/org.openoffice.Office.Common/Drawinglayer"_ustr, u"en-US"_ustr, true));
    auto x = u"OverlayBuffer_Calc"_ustr, y = u"OverlayBuffer_Writer"_ustr;
    auto& members = static_cast<Access&>(*drawing).getNode()->getMembers();
    auto frozen = members.defaultField251(y);
    assert(frozen && frozen->frozen251() && frozen == members.defaultField251(x));
    auto prior = properties();
    auto keys = drawing->getElementNames();
    assert(keys.hasElements() && drawing->hasElements());
    assert(drawing->hasPropertyByName(x) && drawing->hasByName(y));
    assert(!drawing->hasPropertyByName(u"no such field"_ustr));
    assert(drawing->getPropertyValue(x) == Any(true) && drawing->getByName(y) == Any(true));
    std::fprintf(stderr, "detached properties %zu\n", properties()-prior);
    if (std::getenv("SST251_READ_ONLY_CHECK")) {
        assert(properties() == prior && members.defaultField251(x) == frozen
               && members.defaultField251(y) == frozen);
    }
    if (std::getenv("SST251_RUN_PATHS")) {
        checkPaths251(*drawing, x, y);
        rtl::Reference<RootAccess> common(new RootAccess(components,
            u"/org.openoffice.Office.Common"_ustr, u"en-US"_ustr, true));
        OUString nested = u"Drawinglayer/OverlayBuffer_Calc"_ustr;
        OUString quoted = u"['Drawinglayer']/['OverlayBuffer_Calc']"_ustr;
        assert(common->hasByHierarchicalName(nested));
        assert(common->getPropertyByHierarchicalName(nested).Name == x);
        assert(common->getByHierarchicalName(quoted) == Any(true));
        common->setHierarchicalPropertyValue(nested, Any(false));
        assert(common->hasPendingChanges() && common->getByHierarchicalName(quoted) == Any(false));
        assert(drawing->getByHierarchicalName(x) == Any(true));
        common->setHierarchicalPropertyValue(quoted, Any(true));
        common->commitChanges();
        assert(!common->hasPendingChanges() && common->getByHierarchicalName(nested) == Any(true));
    }
    report(keys);
    drawing->setPropertyValue(x,Any(false));
    assert(drawing->hasPendingChanges() && drawing->getPropertyValue(x) == Any(false));
    assert(drawing->getPropertyValue(y) == Any(true));
    report(drawing->getElementNames());
    drawing->commitChanges();
    assert(drawing->getPropertyValue(x) == Any(false) && drawing->getPropertyValue(y) == Any(true));
    report(drawing->getElementNames());
    assert(!missing.calls);
    return 0;
}
