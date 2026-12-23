// SPDX-License-Identifier: MPL-2.0
// Compile the generated group dispatcher with observable configuration readers.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string_view>
#include <unordered_map>
#include <vector>

using OUString = std::u16string_view;
constexpr OUString operator ""_ustr(const char16_t* p, std::size_t n) { return {p,n}; }
template<typename T> struct Sequence : std::vector<T> {
    bool hasElements() const { return !this->empty(); }
};
using PropertyValue = int;
using Result = Sequence<Sequence<PropertyValue>>;
using AddonToolBars = Result;
using AddonNotebookBars = Result;
constexpr OUString paths[] = {
    u"AddonUI/AddonMenu", u"AddonUI/OfficeMenuBar", u"AddonUI/OfficeToolBar",
    u"AddonUI/OfficeNotebookBar", u"AddonUI/OfficeHelp", u"AddonUI/Images",
    u"AddonUI/OfficeMenuBarMerging/", u"AddonUI/OfficeToolbarMerging/",
    u"AddonUI/OfficeNotebookBarMerging/", u"AddonUI/OfficeStatusbarMerging/"
};

struct AddonsOptions_Impl {
    using ImageEntry = int;
    using ImageManager = std::unordered_map<OUString,int>;
    // DECLARATIONS
    bool HasAssociatedImages(const OUString&);
    int GeneratePrefixURL();
    std::array<unsigned,10> reads{}, loads{}, serial{};
    unsigned enabled = 0, popup = 0, labels = 0, contributions = 0;
    int failure = -1;

    Sequence<OUString> GetNodeNames(OUString path) {
        auto i = std::find(std::begin(paths),std::end(paths),path)-paths;
        assert(i < 10);
        ++reads[i];
        Sequence<OUString> nodes;
        if (enabled & (1u << i)) nodes.push_back(path);
        return nodes;
    }
    void simulate(unsigned group,const Sequence<OUString>& nodes) {
        assert(nodes.size()==1 && nodes.front()==paths[group]);
        assert(static_cast<unsigned>(m_active251)==group);
        assert(labels==1);
        ++loads[group];
        if (group==0 || group==1 || group==4 || group==6)
            serial[group]=GeneratePrefixURL();
        if (contributions & (1u << group)) {
            if (group!=5 || !HasAssociatedImages(u"shared"))
                Images251().emplace(u"shared",group);
        }
        if (failure==int(group)) throw std::runtime_error("provider failed");
    }
};

void AddonsOptions_Impl::Labels251() { ++labels; m_labels251 = true; }
// DEFINITIONS

int main() {
    using Options = AddonsOptions_Impl;
    using Part = Options::Part251;
    Options empty;
    for (auto part : {Part::Bar,Part::Menu,Part::MergeMenu,Part::Status,Part::Help})
        for (int repeat=0;repeat<3;++repeat)
            empty.Require251(part);
    assert((empty.reads==std::array<unsigned,10>{1,1,0,0,1,0,1,0,0,1}));
    assert(empty.labels==0 && empty.loads==decltype(empty.loads){});
    for (const auto& image : empty.m_images251) assert(!image);

    for (unsigned group=0;group<10;++group) {
        Options state;
        state.enabled=1u<<group;
        const auto part=static_cast<Part>(group);
        if (group==5) {
            state.contributions=1u<<group;
            assert(*state.FindImage251(u"shared")==5);
        } else {
            state.Require251(part);
        }
        const auto calls=state.reads;
        state.Require251(part);
        assert(state.reads==calls && state.loads[group]==1);
        for (unsigned i=0;i<10;++i)
            if (i!=group) assert(!state.loads[i]);
        state.Invalidate251();
        assert(state.reads==calls && !state.m_ready251);
        state.enabled=0;
        state.Require251(part);
        assert(state.reads[group]==2 && state.loads[group]==1);
    }
    // Ask for the last popup producer first. Every preceding popup
    // producer must get the same serial as in the original full walk.
    Options menus;
    menus.enabled=1023;
    menus.Require251(Part::MergeMenu);
    assert((menus.serial==std::array<unsigned,10>{1,2,0,0,3,0,4,0,0,0}));
    assert((menus.reads==std::array<unsigned,10>{1,1,0,0,1,0,1,0,0,0}));
    // Every combination of image providers, including a missing URL,
    // late demand for earlier providers, duplicates and a fresh generation.
    for (unsigned mask=0;mask<512;++mask) {
        Options images;
        images.enabled=1023;
        images.contributions=mask;
        images.Require251(Part::MergeNotebook);
        images.Require251(Part::Tools);
        auto* found=images.FindImage251(u"shared");
        if (!mask) assert(!found);
        else assert(found && *found==__builtin_ctz(mask));
        const auto calls=images.reads;
        assert(images.FindImage251(u"shared")==found && calls==images.reads);
        assert(images.reads[9]==0);
        images.Invalidate251();
        images.contributions=1;
        assert(*images.FindImage251(u"shared")==0);
        for (unsigned i=1;i<10;++i) assert(images.reads[i]==calls[i]);
    }
    Options fault;
    fault.enabled=fault.contributions=1u<<2;
    fault.failure=2;
    try { fault.Require251(Part::Tools); assert(false); }
    catch (const std::runtime_error&) {}
    assert(!fault.m_ready251 && !fault.m_images251[2]);
    assert(fault.m_aCachedToolBarPartProperties.empty());
    assert(fault.m_aCachedToolBarPartResourceNames.empty());
    fault.Require251(Part::Status);
    fault.failure=-1;
    fault.Require251(Part::Tools);
    assert(fault.m_aCachedToolBarPartProperties.size()==1 && fault.reads[2]==2);
    assert(fault.m_aCachedToolBarPartResourceNames.size()==1);
    for (auto part : {Part::MergeTools,Part::MergeNotebook}) {
        Options state;
        unsigned i=static_cast<unsigned>(part);
        state.enabled=state.contributions=1u<<i;
        state.failure=int(i);
        try { state.Require251(part); assert(false); }
        catch (const std::runtime_error&) {}
        auto& list=part==Part::MergeTools ? state.m_aCachedToolbarMergingInstructions
                                          : state.m_aCachedNotebookBarMergingInstructions;
        assert(list.empty() && !state.m_images251[i] && !state.m_ready251);
        state.failure=-1;
        state.Require251(part);
        assert(list.size()==1 && state.reads[i]==2);
    }
    std::cout<<"10 groups, popup order, 512 image combinations, invalidation and retry passed\n";
}
