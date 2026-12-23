// SPDX-License-Identifier: MPL-2.0
// Generated method bodies run against instrumented host stand-ins for UNO.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
using View = std::u16string_view;
struct OUString : View {
    using View::View;
    constexpr OUString(View value) : View(value) {}
    constexpr OUString() = default;
    int getLength() const { return int(size()); }
    bool equalsIgnoreAsciiCase(View rhs) const {
        return std::equal(begin(),end(),rhs.begin(),rhs.end(),[](auto left, auto right){
            return left == (right >= 'A' && right <= 'Z' ? right + 32 : right);
        });
    }
};
constexpr OUString operator""_ustr(const char16_t* s, size_t len) { return OUString(s,len); }
struct Node;
struct Ref {
    Node* ptr = nullptr;
    Ref() = default;
    explicit Ref(Node* p) : ptr(p) {}
    Ref(Ref other, int);
    Node* operator->() const { return ptr; }
    bool is() const { return ptr; }
};
int visits;
struct Node {
    View ns, name;
    bool element = true;
    Ref first{}, next{};
    Ref getFirstChild() { return first; }
    Ref getNextSibling() { ++visits; return next; }
    View getNodeName() { return name; }
    View getNamespaceURI() { return ns; }
};
Ref::Ref(Ref other, int) : ptr(other->element ? other.ptr : nullptr) {}
namespace css::xml::dom { struct XElement {}; }
namespace css::uno {
    template<class T> using Reference = Ref;
    constexpr int UNO_QUERY = 0;
    struct RuntimeException { explicit RuntimeException(View) {} };
}
constexpr View s_nsDC = u"DC", s_nsODFMeta = u"META";
@FIELDS@
struct SfxDocumentMetaData {
    using Node251 = Ref;
    Ref m_xDoc, m_xParent;
    Node doc{}, parent{};
    std::array<Ref,22> m_meta;
    std::array<std::vector<Ref>,5> m_metaList;
    int builds = 0, fail = 0;
    Ref createDOM() {
        ++builds;
        if (fail == 1) throw 1;
        return Ref(&doc);
    }
    Ref parent251(Ref ref) {
        assert(ref.ptr == &doc);
        if (fail == 2) throw 2;
        return Ref(&parent);
    }
    void ensureDocument251();
    void index251();
};
@INDEX@
void metadata() {
    SfxDocumentMetaData doc;
    for (size_t i=0; i<std::size(fields251); ++i) {
        assert(slot251(fields251[i], i>=22) == (i>=22 ? i-22 : i));
        try { slot251(fields251[i], i<22); assert(false); }
        catch (const css::uno::RuntimeException&) {}
    }
    assert(doc.builds == 0 && !doc.m_xParent.is());
    for (int i : {1,2}) {
        doc.fail = i;
        try { doc.ensureDocument251(); assert(false); }
        catch (int e) { assert(e == i); }
        assert(!doc.m_xDoc.is() && !doc.m_xParent.is());
    }
    doc.fail = 0;
    doc.ensureDocument251();
    doc.ensureDocument251();
    assert(doc.builds == 3 && doc.m_xDoc.is() && doc.m_xParent.is());
    std::vector<Node> nodes;
    for (auto name : fields251) {
        auto ns = name[0] == 'd' ? s_nsDC : s_nsODFMeta;
        auto tag = name.substr(name.find(':')+1);
        nodes.push_back({ns,tag,false});
        nodes.push_back({u"other",tag});
        nodes.push_back({ns == s_nsDC ? s_nsODFMeta : s_nsDC,tag});
        nodes.push_back({ns,tag});
        nodes.push_back({ns,tag});
    }
    nodes.push_back({s_nsDC,u"unknown"});
    size_t previous = 0;
    for (int trial=0; trial<5; ++trial) {
        std::rotate(nodes.begin(),nodes.begin()+17,nodes.end());
        for (size_t i=0; i<nodes.size(); ++i)
            nodes[i].next = i+1<nodes.size() ? Ref(&nodes[i+1]) : Ref();
        doc.parent.first = Ref(nodes.data());
        visits = 0;
        doc.index251();
        assert(size_t(visits) == nodes.size());
        previous = 0;
        for (size_t i=0; i<std::size(fields251); ++i) {
            View field = fields251[i];
            std::vector<Node*> matches;
            for (auto& node : nodes) {
                ++previous;
                if (node.element && node.ns == (field.substr(0,2)==u"dc" ? s_nsDC : s_nsODFMeta)
                    && node.name == field.substr(field.find(':')+1)) {
                    matches.push_back(&node);
                    if (i<22) break;
                }
            }
            if (i<22) assert(doc.m_meta[i].ptr == matches.at(0));
            else {
                auto& found = doc.m_metaList[i-22];
                assert(found.size()==2 && matches.size()==2);
                for (size_t j=0; j<found.size(); ++j) assert(found[j].ptr == matches[j]);
            }
        }
    }
    std::cout << "Final fixture element visits " << previous << " -> " << visits << '\n';
    doc.parent.first = {};
    doc.index251();
    for (auto& item : doc.m_meta) assert(!item.is());
    for (auto& list : doc.m_metaList) assert(list.empty());
}

using sal_Int32 = int;
using LanguageType = int;
@VARIABLES@
struct SubstitutePathVariables {
    PredefinedPathVariables m_aPreDefVars{};
    @ORDER@
    int conversions = 0;
    bool fail = false;
    void SetPredefinedPathVariables() {}
    OUString GetPathVariableValue(OUString input) {
        ++conversions;
        if (fail) throw 1;
        assert(input == u"/bin:/usr/bin");
        return u"file:///bin;file:///usr/bin"_ustr;
    }
    void impl_initialize();
    void prepare() {
        @SORT@
    }
};
@INITIALIZE@
@VALUE@
void paths() {
    SubstitutePathVariables obj;
    for (int i=0;i<PREDEFVAR_COUNT;++i) {
        View key = aFixedVarTable[i].pVarName;
        assert(lookup251(key,true)==i && lookup251(key,false)==i);
        assert(lookup251(key.substr(2,key.size()-3),false,true)==i);
        std::u16string upper(key);
        upper[2] -= 32;
        assert(lookup251(upper,true)==i && lookup251(upper,false)==PREDEFVAR_COUNT);
        obj.m_aPreDefVars.m_FixedVar[i] = aFixedVarTable[i].pVarName;
    }
    for (View bad : {u"",u"$()",u"$(work",u"$(paThs)",u"$(pàth)",u"x$(work)"})
        assert(lookup251(bad,true)==PREDEFVAR_COUNT);
    obj.m_aPreDefVars.m_FixedVar[PREDEFVAR_PATH] = u"/bin:/usr/bin"_ustr;
    for (int round=0; round<3; ++round) {
        obj.impl_initialize();
        assert(!obj.m_sorted251);
        std::vector<ReSubstFixedVarOrder> old;
        for (int i=0; i<PREDEFVAR_COUNT; ++i)
            if (i!=PREDEFVAR_WORKDIRURL && i!=PREDEFVAR_PATH)
                old.push_back({obj.m_aPreDefVars.m_FixedVar[i].getLength(),PreDefVariable(i)});
        std::sort(old.begin(),old.end());
        obj.m_aPreDefVars.m_FixedVar[PREDEFVAR_WORK] = u"temporary work folder"_ustr;
        obj.prepare();
        obj.prepare();
        assert(obj.m_sorted251 && old.size()==obj.m_aReSubstFixedVarOrder.size());
        for (size_t i=0; i<old.size(); ++i)
            assert(old[i].eVariable==obj.m_aReSubstFixedVarOrder[i].eVariable);
    }
    assert(obj.value251(PREDEFVAR_HOME)==u"$(home)" && obj.conversions==0);
    obj.fail = true;
    try { obj.value251(PREDEFVAR_PATH); assert(false); } catch (int) {}
    assert(!obj.m_pathReady251);
    obj.fail = false;
    for (int i=0; i<3; ++i) assert(obj.value251(PREDEFVAR_PATH)==u"file:///bin;file:///usr/bin");
    assert(obj.conversions==2);
    std::cout << "20 names, reverse order, reinitialization, failure and reuse passed\n";
}
int main() { metadata(); paths(); }
