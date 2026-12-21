// SPDX-License-Identifier: MPL-2.0
#include <unoidl/unoidl.hxx>
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <vector>

#ifdef FULL_READER251
static unsigned long strings251;
#else
extern unsigned long strings251, entities251;
#endif
using Names = std::vector<OUString>;
using Mgr = rtl::Reference<unoidl::Manager>;
using Entity = unoidl::Entity;
static Mgr open(std::initializer_list<std::string> files)
{
    Mgr registry(new unoidl::Manager);
    for (auto const& file : files)
        registry->addProvider(u"file://"_ustr + OUString::fromUtf8(file));
    return registry;
}

static bool full(Mgr const& mgr, OUString const& key, Names& names)
{
    auto entity = mgr->findEntity(key);
    if (!entity.is() || entity->getSort() != Entity::SORT_INTERFACE_TYPE)
        return false;
    names.clear();
    for (auto const& b : static_cast<unoidl::InterfaceTypeEntity*>(
            entity.get())->getDirectMandatoryBases())
        names.push_back(b.name);
    return true;
}

static void compare(Mgr const& mgr, OUString const& key, int& found,
                    unsigned long& before, unsigned long& after)
{
    Names reference{u"untouched"_ustr};
    auto start = strings251;
    bool ok = full(mgr,key,reference);
    if (ok)
        before += strings251-start;
#ifdef FULL_READER251
    (void)after;
#else
    for (int repeat = 0; repeat != 2; ++repeat) {
        Names actual{u"untouched"_ustr};
        start = strings251;
        auto bodies = entities251;
        assert(mgr->mandatoryBases251(key,actual) == ok && actual == reference);
        if (ok) {
            assert(bodies == entities251);
            if (!repeat)
                after += strings251-start;
        }
    }
#endif
    if (ok)
        ++found;
    std::cout << key << ' ' << ok;
    for (auto const& name : reference)
        std::cout << ' ' << name;
    std::cout << '\n';
}

int main(int argc, char** argv)
{
    assert(argc == 3);
    const std::string dir = argv[1], fixtures = argv[2];
    int count = 0, found = 0;
    unsigned long before = 0, after = 0;
    unsigned provider = 0;
    std::vector<Mgr> managers;
    for (auto path : {"/types.rdb","/types/offapi.rdb","/types/oovbaapi.rdb"})
        managers.push_back(open({dir+path}));
    std::string word;
    while (std::cin >> provider >> word) {
        compare(managers.at(provider),OUString::fromUtf8(word),found,before,after);
        ++count;
    }
#ifndef FULL_READER251
    assert(count > 0 && found > 0 && after < before);
    std::cerr << count << " registry entries, " << found << " interfaces, "
              << before << " full and " << after << " projected indexed string reads\n";
#endif
    OUString query = u"Probe"_ustr;
    for (auto const& files : {std::vector<std::string>{"first","second"},
                              {"second","first"},{"other","first"},{"miss","first"}}) {
        auto mgr = open({fixtures+'/'+files[0],fixtures+'/'+files[1]});
        compare(mgr,query,found,before,after);
        compare(mgr,u"Probe.Absent"_ustr,found,before,after);
        compare(mgr,u"Unknown"_ustr,found,before,after);
#ifndef FULL_READER251
        Names parents;
        bool yes = mgr->mandatoryBases251(query,parents);
        if (files[0]=="other")
            assert(!yes);
        else if (files[0]=="second")
            assert(yes && parents.empty());
        else
            assert(yes && parents == Names({u"alpha.One"_ustr,u"beta.Two"_ustr}));
#endif
    }
#ifndef FULL_READER251
    for (auto bad : {"truncated","name","annotations","offset","kind","count"}) {
        auto mgr = open({fixtures+'/'+bad,fixtures+"/second"});
        for (int repeat=0;repeat!=2;++repeat) {
            Names values{u"unchanged"_ustr};
            try {
                mgr->mandatoryBases251(query,values);
                assert(false);
            } catch (unoidl::FileFormatException const&) {
                assert(values == Names{u"unchanged"_ustr});
            }
        }
    }
    // Only reflection requests the method tail. The short read never
    // satisfies a subsequent request for the full interface.
    auto delayed = open({fixtures+"/tail"});
    Names values;
    assert(delayed->mandatoryBases251(query,values) && values.empty());
    try { full(delayed,query,values); assert(false); }
    catch (unoidl::FileFormatException const&) {}
    std::cerr << "Ordered and annotated parents, overrides, misses, bad records, retry and deferred reflection passed\n";
#endif
}
