// SPDX-License-Identifier: MPL-2.0
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <unordered_map>
#include <vector>
#include "xstor-children251.hxx"
struct SotElement_Impl {};
struct OUString {
    int value;
    bool operator==(const OUString&) const = default;
    bool equalsIgnoreAsciiCase(OUString other) const { return value == -other.value; }
};
struct Hash { size_t operator()(OUString s) const { return s.value; } };
namespace container { struct NoSuchElementException {}; }
#include "lookup.inc"
#ifdef TRIAL
using Entries = StorageChildren251;
static_assert(sizeof(Entries) == 2*sizeof(void*));
#else
using Entries = std::vector<SotElement_Impl*>;
#endif
struct Storage {
    std::unordered_map<OUString,Entries,Hash> m_aChildrenMap;
    bool m_bRepairPackage = false;
};
static void renameEntry(Storage* m_pImpl, OUString aElementName, OUString aNewName,
                        SotElement_Impl* pElement) {
#include "rename.inc"
}
int main() {
    Storage store;
    auto& map = store.m_aChildrenMap;
    SotElement_Impl item[128];
    map[{1}].push_back(item);
    map[{1}].push_back(item+1);
    map[{2}].push_back(item+2);
    renameEntry(&store, {1}, {2}, item+1);
    assert(map.at({2}).begin()[1] == item+1);
    const auto& original = map.at({1});
    auto stale = std::find(original.begin(),original.end(),item+1) != original.end();
    std::printf("old name retains renamed pointer %d\n",int(stale));
#ifdef TRIAL
    assert(!stale);
    store.m_bRepairPackage = true;
    map.max_load_factor(0.01f);
    renameEntry(&store, {-1}, {3}, item);
    assert(!map.count({1}) && *map.at({3}).begin()==item);
    auto& group = map.at({2});
    group.remove(item+2);
    assert(group.end()-group.begin()==1 && *group.begin()==item+1);
    group.remove(item+1);
    assert(group.empty());
#else
    assert(stale);
#endif
    for (int n=1; n<=128; ++n) {
        Entries entries;
        for (int i=0; i<n; ++i) entries.push_back(item+i);
        for (auto it=entries.begin();it!=entries.end();) {
            if ((*it-item)%2==0) it=entries.erase(it);
            else ++it;
        }
        int i=1;
        for (auto pointer: entries) { assert(pointer==item+i); i+=2; }
        while (!entries.empty()) entries.erase(entries.begin());
        entries.push_back(item);
        auto after = entries.erase(entries.begin()); assert(after==entries.end());
    }
}
