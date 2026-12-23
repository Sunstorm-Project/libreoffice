// SPDX-License-Identifier: MPL-2.0
// Use the same provider and recursive comparison as the schema checks.
static int checkBranches251(char** argv)
{
    // The auxiliary slot also stores layers outside the 16-bit range.
    for (auto layer : {-1, 65533, 65534, 65535, INT_MAX-1, INT_MAX}) {
        Ref original = new GroupNode(layer, false, {});
        original->setFinalized(17);
        original->setDescription(u"metadata"_ustr);
        auto cloned = original->clone(true);
        assert(cloned->getLayer() == layer && cloned->getFinalized() == 17);
        original->setFinalized(Data::NO_LAYER);
        original->setDescription({});
        assert(original->getLayer() == layer);
        original->setLayer(INT_MAX);
        assert(original->getLayer() == INT_MAX && cloned->getLayer() == layer);
    }
    rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
    layers(argv[2]);
    Components prior(context(left.get()));
    layers(argv[3]);
    Components trial(context(right.get()));
    std::ifstream list(argv[4]);
    std::vector<std::string> paths;
    for (std::string path; std::getline(list, path);)
        paths.push_back(path);
    assert(!paths.empty());
    std::vector<Ref> before, after;
    auto start = live();
    for (auto const& path : paths) before.push_back(lookup(prior, path));
    auto mid = live();
    for (auto const& path : paths) after.push_back(lookup(trial, path));
    auto finish = live();
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::printf("Parent access %zu -> %zu live property nodes\n", mid-start, finish-mid);
    assert(mid-start > finish-mid && right->requests.empty());
    std::fprintf(stderr, "begin requested branches\n");
    for (unsigned pass = 0; pass != 2; ++pass) {
        auto first = live();
        auto calls = right->requests.size();
        props = groups = leaves = 0;
        for (size_t i = 0; i != paths.size(); ++i) {
            assert(lookup(trial, paths[i]) == after[i]);
            if (!pass && i%2 == 0)
                compare(prior, trial, before[i]->clone(true), after[i]->clone(true));
            compare(prior, trial, before[i], after[i]);
        }
        std::printf("Pass %u branches %zu properties %u localized %u\n", pass, paths.size(), props, leaves);
        assert(left->requests == right->requests);
        if (pass) assert(first == live() && right->requests.size() == calls);
        std::fprintf(stderr, "finished branch pass %u\n", pass);
    }

    std::string path = "component org.openoffice.Office.Calc UnitConversion";
    layers(argv[5]);
    Components damaged(context(right.get()));
    auto branch = lookup(damaged, path);
    branch->setDescription(u"pending"_ustr);
    branch->setDescription({});
    branch->setFinalized(Data::NO_LAYER);
    auto count = live();
    for (int attempt = 0; attempt != 2; ++attempt) {
        try {
            branch->getMembers();
            assert(false);
        } catch (css::uno::RuntimeException const& e) {
            assert(e.Message == u"invalid op invalid");
        }
        assert(count == live());
    }
    assert(!lookup(damaged, "component org.openoffice.Office.Calc Content")->getMembers().empty());
    OUString url = "file://" + OUString::fromUtf8(argv[3]);
    rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
        "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[6]));
    Components changed(context(right.get()));
    for (int pass = 0; pass != 2; ++pass) {
        auto factor = lookup(changed, path+" CR1 Factor");
        assert(static_cast<PropertyNode*>(factor.get())->getValue(changed) == Any(31.25));
        assert(lookup(changed, path+" CR2 Factor").is());
    }
    std::puts("Repeated failures, independent sibling and override passed");
    return 0;
}

// Measure one module per process. The first phase includes global settings,
// so any new cost on unrelated metadata is visible in both configurations.
extern "C" std::size_t __sanitizer_get_current_allocated_bytes();
static int branchCosts251(char** argv)
{
    rtl::Reference<MissingProvider> provider(new MissingProvider);
    layers(argv[2]);
    std::vector<Ref> branches;
    branches.reserve(8);
    std::string prefix = std::string_view(argv[3]) == "Setup"
        ? "component org.openoffice.Setup Office Factories "
        : "component org.openoffice.Office."+std::string(argv[3])+" ";
    auto start = std::clock();
    Components c(context(provider.get()));
    for (int i = 4; argv[i]; ++i)
        branches.push_back(lookup(c, prefix+argv[i]));
    auto report = [&](const char* step) {
        auto end = std::clock();
        auto bytes = __sanitizer_get_current_allocated_bytes();
        std::printf("%s %zu %zu %.6f\n", step, live(), bytes,
                    1000.0*(end-start)/CLOCKS_PER_SEC);
        start = std::clock();
    };
    report("parent");
    for (int pass = 0; pass != 2; ++pass) {
        for (auto const& branch : branches)
            assert(!branch->getMembers().empty());
        report(pass ? "repeat" : "first");
    }
    assert(provider->requests.empty());
    return 0;
}
