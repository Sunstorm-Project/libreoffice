// SPDX-License-Identifier: MPL-2.0
// Generated method bodies run against instrumented host stand-ins for UNO.
#include <algorithm>
#include <array>
#include <memory>
#include <mutex>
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
    bool isEmpty() const { return empty(); }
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
    void clear() { ptr = nullptr; }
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
    template<class T> struct Sequence : std::vector<T> {
        using std::vector<T>::vector;
        bool hasElements() const { return !this->empty(); }
    };
    template<class T> using Reference = Ref;
    constexpr int UNO_QUERY = 0;
    struct RuntimeException { explicit RuntimeException(View) {} };
}
constexpr View s_nsDC = u"DC", s_nsODFMeta = u"META";
@FIELDS@
@PENDING@
struct SfxDocumentMetaData {
    using Node251 = Ref;
    Ref m_xDoc, m_xParent;
    Node doc{}, parent{};
    std::array<Ref,22> m_meta;
    std::array<std::vector<Ref>,5> m_metaList;
    int builds = 0, fail = 0;
    Ref createDOM() {
        emitted.clear();
        attrs.clear();
        ++builds;
        if (fail == 1) throw 1;
        return Ref(&doc);
    }
    Ref parent251(Ref ref) {
        assert(ref.ptr == &doc);
        if (fail == 2) throw 2;
        return Ref(&parent);
    }
    using Guard = std::unique_lock<std::mutex>;
    using Pairs = PendingMeta251::Pairs;
    std::unique_ptr<PendingMeta251> m_pending251;
    Pairs emitted, attrs;
    Ref m_xUserDefined;
    int m_savedNS251 = 0;
    OUString m_TemplateName, m_TemplateURL, m_AutoloadURL, m_DefaultTarget;
    int m_TemplateDate = 0, m_AutoloadSecs = 0;
    bool isValidDateTime(int d) { return d != 0; }
    bool clone(SfxDocumentMetaData* pNew) {
@CLONE@
            return true;
        }
        return false;
    }
    void ensureDocument251(Guard&);
    bool setMetaText(Guard& rGuard, OUString name, OUString i_rValue) {
@WRITE@
        assert(m_xDoc.is());
        if (fail == 3 && !emitted.empty()) throw 3;
        emitted.emplace_back(name,i_rValue);
        m_meta[slot] = Ref(&parent);
        return true;
    }
    void updateElement(Guard&, OUString name, const Pairs* attributes) {
        assert(m_xDoc.is());
        if (fail == 4) throw 4;
        emitted.emplace_back(name,OUString());
        attrs = *attributes;
    }
    using List = PendingMeta251::List;
    List readList(View name) const {
@LISTREAD@
        throw 8;
    }
    bool setMetaList(Guard& rGuard, const OUString& name,
                     const List& i_rValue, const void* i_pAttrs) {
@LIST@
        for (const auto& value : i_rValue) {
            emitted.emplace_back(name,value);
            m_metaList[slot251(name,true)].push_back(Ref(&parent));
            if (fail==5) throw 5;
        }
        return true;
    }
    void stats(Guard& g, Pairs attributes) {
@STATS@
    }
    OUString read(View name) {
@READ@
        throw 5;
    }
    OUString attr(OUString name, OUString i_attr) {
@ATTR@
        throw 6;
    }

    void index251();
};
@INDEX@
void pending() {
    std::mutex mutex;
    std::unique_lock guard(mutex);
    SfxDocumentMetaData doc, copy;
    constexpr auto title = u"dc:title"_ustr, author = u"dc:creator"_ustr;
    constexpr auto stats = u"meta:document-statistic"_ustr, pages = u"meta:page-count"_ustr;
    assert(!doc.setMetaText(guard,title,{}) && !doc.m_pending251);
    assert(doc.setMetaText(guard,title,u"first"));
    assert(!doc.setMetaText(guard,title,u"first"));
    assert(doc.setMetaText(guard,title,u"second"));
    assert(doc.read(title)==u"second");
    doc.stats(guard,{});
    assert(doc.m_pending251->elements.back().name==stats);
    assert(doc.setMetaText(guard,author,u"A & B"));
    assert(doc.setMetaText(guard,title,{}));
    assert(doc.read(title).empty());
    assert(doc.setMetaText(guard,title,u"third"));
    doc.stats(guard,{{pages,u"7"},{pages,u"8"}});
    assert(doc.attr(stats,pages)==u"8" && doc.attr(title,pages).empty());
    doc.m_savedNS251 = 42;
    assert(doc.clone(&copy) && copy.m_savedNS251 == 42);
    assert(copy.setMetaText(guard,title,u"copy"));
    copy.stats(guard,{});
    assert(copy.attr(stats,pages).empty() && doc.attr(stats,pages)==u"8");
    assert(doc.read(title)==u"third" && !doc.builds && !copy.builds);
    doc.m_AutoloadSecs = 1;
    assert(!doc.clone(&copy));
    doc.m_AutoloadSecs = 0;
    for (int failure : {1,2,3,4}) {
        doc.fail = failure;
        try { doc.ensureDocument251(guard); assert(false); }
        catch (int e) { assert(e == failure); }
        assert(!doc.m_xDoc.is() && !doc.m_xParent.is());
        for (auto& ref : doc.m_meta) assert(!ref.is());
        assert(doc.read(title)==u"third" && doc.attr(stats,pages)==u"8");
    }
    doc.fail = 0;
    doc.ensureDocument251(guard);
    doc.ensureDocument251(guard);
    assert(!doc.m_pending251 && !doc.clone(&copy) && doc.builds==5);
    assert((doc.emitted==PendingMeta251::Pairs{{author,u"A & B"},{title,u"third"},{stats,{}}}));
    assert(doc.attrs.size()==2 && doc.attrs.back().second==u"8");
    assert(!PendingMeta251::plain(u"a\0b"_ustr));
    assert(!PendingMeta251::plain(u"\U0001f30d"_ustr));
    assert(copy.setMetaText(guard,title,u"line\nbreak"));
    assert(copy.builds==1 && copy.emitted.size()==4 && !copy.m_pending251);
    assert(copy.emitted[2].first==stats && copy.attrs.empty());
    std::cout << "Deferred metadata, clone independence, ordered replay and retry passed\n";
}
void lists() {
    std::mutex mutex;
    std::unique_lock guard(mutex);
    SfxDocumentMetaData doc, clone;
    auto key=u"meta:keyword"_ustr;
    auto title=u"dc:title"_ustr;
    auto author=u"dc:contributor"_ustr;
    auto stats=u"meta:document-statistic"_ustr;
    PendingMeta251::List values{u"one",u"",u"one"};
    assert(!doc.setMetaList(guard,key,{},nullptr) && !doc.m_pending251);
    assert(doc.setMetaList(guard,key,values,nullptr));
    assert(doc.setMetaText(guard,title,u"hello"));
    doc.stats(guard,{});
    assert(!doc.setMetaList(guard,key,values,nullptr));
    assert(doc.m_pending251->elements.front().name==key);
    assert(doc.clone(&clone));
    assert(doc.setMetaList(guard,key,{u"B",u"A"},nullptr));
    assert(doc.setMetaList(guard,author,{u"Name"},nullptr));
    assert(doc.setMetaList(guard,author,{},nullptr));
    assert(doc.readList(author).empty() && clone.readList(key)==values);
    assert(doc.builds==0 && clone.builds==0);
    doc.fail=5;
    try { doc.ensureDocument251(guard); assert(false); } catch(int e) { assert(e==5); }
    for (auto& list : doc.m_metaList) assert(list.empty());
    assert(!doc.m_xDoc.is() && doc.readList(key).size()==2);
    doc.fail=0;
    doc.ensureDocument251(guard);
    assert((doc.emitted==PendingMeta251::Pairs{{title,u"hello"},{stats,{}},{key,u"B"},{key,u"A"}}));
    clone.setMetaList(guard,author,{u"two\nlines"},nullptr);
    assert(clone.builds==1 && !clone.m_pending251);
    assert((clone.emitted==PendingMeta251::Pairs{{key,u"one"},{key,{}},{key,u"one"},
                                                {title,u"hello"},{stats,{}},{author,u"two\nlines"}}));
    std::cout << "Deferred lists, ordering, empty and repeated values, clone and rollback passed\n";
}
void metadata() {
    std::mutex mutex;
    std::unique_lock guard(mutex);
    SfxDocumentMetaData doc;
    for (size_t i=0; i<std::size(fields251); ++i) {
        assert(slot251(fields251[i], i>=22) == (i>=22 ? i-22 : i));
        try { slot251(fields251[i], i<22); assert(false); }
        catch (const css::uno::RuntimeException&) {}
    }
    assert(doc.builds == 0 && !doc.m_xParent.is());
    for (int i : {1,2}) {
        doc.fail = i;
        try { doc.ensureDocument251(guard); assert(false); }
        catch (int e) { assert(e == i); }
        assert(!doc.m_xDoc.is() && !doc.m_xParent.is());
    }
    doc.fail = 0;
    doc.ensureDocument251(guard);
    doc.ensureDocument251(guard);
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
        assert(!obj.m_reverseCount251);
        std::vector<ReSubstFixedVarOrder> old;
        for (int i=0; i<PREDEFVAR_COUNT; ++i)
            if (i!=PREDEFVAR_WORKDIRURL && i!=PREDEFVAR_PATH)
                old.push_back({obj.m_aPreDefVars.m_FixedVar[i].getLength(),PreDefVariable(i)});
        std::sort(old.begin(),old.end());
        obj.m_aPreDefVars.m_FixedVar[PREDEFVAR_WORK] = u"temporary work folder"_ustr;
        obj.prepare();
        obj.prepare();
        assert(obj.m_reverseCount251==old.size() && old.size()==obj.m_aReSubstFixedVarOrder.size());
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
int main() { pending(); lists(); metadata(); paths(); }
