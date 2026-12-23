// SPDX-License-Identifier: MPL-2.0
#include "data.hxx"
#include "groupnode.hxx"
#include "setnode.hxx"
#include <com/sun/star/uno/RuntimeException.hpp>
#include <cassert>
#include <cstdio>
#include <string>

using namespace configmgr;
extern "C" std::size_t __sanitizer_get_current_allocated_bytes();
static thread_local unsigned calls;
extern "C" __attribute__((no_sanitize_address)) void __sanitizer_malloc_hook(
    const volatile void*, std::size_t) { ++calls; }

int main() {
    Data data;
    auto single = u"CustomSettingNotInRegistry"_ustr;
    OUString parsed;
    bool isSet = true;
    auto startSingle = calls;
    assert(Data::parseSegment(single, 0, &parsed, &isSet, nullptr) == single.getLength());
    assert(!isSet && parsed.pData == single.pData && calls == startSingle);
    auto component = u"org.openoffice.TypeDetection.Filter"_ustr;
    auto type = u"Filter"_ustr;
    auto full = Data::fullTemplateName(component, type);
    assert(full == u"org.openoffice.TypeDetection.Filter:Filter");
    auto group = rtl::Reference<Node>(new GroupNode(2, false, OUString()));
    auto set = rtl::Reference<Node>(new SetNode(2, full, OUString()));
    auto item = rtl::Reference<Node>(new GroupNode(2, false, full));
    data.getComponents()[component] = group;
    group->getMembers()[u"Filters"_ustr] = set;
    set->getMembers()[u"Text"_ustr] = item;
    set->getMembers()[u"a&'\"/é"_ustr] = item;
    set->setFinalized(7);
    auto path = u"/org.openoffice.TypeDetection.Filter/Filters"_ustr;
    auto resolve = [&](OUString const& input, OUString const& expected, Node* target) {
        OUString out;
        int layer = 0;
        std::vector<OUString> parts;
        assert(data.resolvePathRepresentation(input, &out, &parts, &layer).get() == target);
        assert(out == expected && layer == 7);
        assert(parts.size() == (target == set.get() ? 2 : 3) && parts.front() == component);
        assert(parts[1] == u"Filters");
        assert(data.resolvePathRepresentation(input, nullptr, nullptr, nullptr).get() == target);
    };
    resolve(path, path, set.get());
    resolve(path + "/", path, set.get());
    resolve(path + "/Text", path + "/Text", item.get());
    resolve(path + "/Filter[\"Text\"]/", path + "/Filter['Text']", item.get());
    resolve(path + "/*['Text']", path + "/Text", item.get());
    resolve(path + u"/Filter['a&amp;&apos;&quot;/é']", path + u"/Filter['a&amp;&apos;&quot;/é']", item.get());
    assert(!data.resolvePathRepresentation(path + "/Absent", nullptr, nullptr, nullptr).is());
    for (auto const& bad : {u"relative"_ustr, u"/org.openoffice.TypeDetection.Filter/Filters/Other['Text']"_ustr,
                            u"/org.openoffice.TypeDetection.Filter/Filters/Filter['a&bad;']"_ustr,
                            u"/org.openoffice.TypeDetection.Filter/Filters/Filter['Text'"_ustr}) {
        try { data.resolvePathRepresentation(bad, nullptr, nullptr, nullptr); assert(false); }
        catch (css::uno::RuntimeException const&) {}
    }
    for (auto const& bad : {u"bad:name"_ustr, u":"_ustr}) {
        try { Data::fullTemplateName(bad, type); assert(false); }
        catch (css::uno::RuntimeException const&) {}
        try { Data::fullTemplateName(component, bad); assert(false); }
        catch (css::uno::RuntimeException const&) {}
    }
    for (int n : {0, 1, 3, 126, 127, 128, 129, 500}) {
        std::u16string s(n, u'Ω');
        if (n > 1) s[1] = 0;
        assert(Data::fullTemplateName(s, u"") == OUString(s + u":"));
        assert(Data::fullTemplateName(u"", s) == OUString(u":" + s));
    }
    // Keep both keys and canonical paths live across the observation.
    struct Entry { OUString full, canonical; std::vector<OUString> parts; };
    Entry entries[100];
    auto before = __sanitizer_get_current_allocated_bytes();
    auto start = calls;
    for (auto& entry : entries) {
        entry.full = Data::fullTemplateName(component, type);
        assert(entry.full == full);
        assert(data.resolvePathRepresentation(path, &entry.canonical, &entry.parts, nullptr) == set);
        assert(entry.canonical == path);
#ifdef SST251_CHECK_NAMES
        assert(entry.canonical.pData == path.pData && entry.full.pData == full.pData);
        for (int i : {0, 1})
            assert(entry.parts[i].pData == entries[0].parts[i].pData);
#endif
    }
    auto count = calls - start;
    auto live = __sanitizer_get_current_allocated_bytes() - before;
    std::printf("100 paths with templates, %u requests and %zu live bytes\n", count, live);
}
