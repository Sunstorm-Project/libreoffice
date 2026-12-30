// SPDX-License-Identifier: MPL-2.0
// Use the build's real UNO sequences, SAX interfaces and AttributeList.
#include <cassert>
#include <array>
#include <memory>
#include <vector>
#include <cstdio>
#include <comphelper/attributelist.hxx>
#include <rtl/ref.hxx>
#include <comphelper/sequence.hxx>
#include <cppuhelper/implbase.hxx>
#include <com/sun/star/beans/StringPair.hpp>
#include <com/sun/star/beans/XPropertySet.hpp>
#include <com/sun/star/beans/XPropertySetInfo.hpp>
#include <com/sun/star/xml/sax/XDocumentHandler.hpp>
#include <com/sun/star/util/DateTime.hpp>
#include "metadata-pending251.inc"

using namespace css::xml::sax;
using css::uno::Reference;
using Namespaces = css::uno::Sequence<css::beans::StringPair>;
constexpr OUString s_nsODF = u"office-uri"_ustr;
constexpr OUString s_nsODFMeta = u"meta-uri"_ustr;
constexpr OUStringLiteral s_nsXLink = u"http://www.w3.org/1999/xlink";
constexpr OUString s_nsDC = u"dc-uri"_ustr;

struct SfxDocumentMetaData {
    using Namespaces251 = Namespaces;
    Namespaces m_savedNS251;
    std::unique_ptr<PendingMeta251> m_pending251;
    Reference<XDocumentHandler> m_xDoc;
    Reference<css::uno::XInterface> m_xUserDefined;
    OUString m_TemplateName, m_TemplateURL, m_AutoloadURL, m_DefaultTarget;
    int m_AutoloadSecs = 0;
    css::util::DateTime m_TemplateDate;
    bool isValidDateTime(const css::util::DateTime& d) { return d.Month != 0; }
    bool stream251(const Reference<XDocumentHandler>&, const Namespaces&, const MetaExtras251&);
};
#include "metadata-stream251.inc"

struct Capture final : cppu::WeakImplHelper<XDocumentHandler> {
    std::vector<OUString> events;
    std::vector<Reference<XAttributeList>> attrs;
    bool fail = false;
    void SAL_CALL startDocument() override { events.emplace_back(u"start"_ustr); }
    void SAL_CALL endDocument() override { events.emplace_back(u"end"_ustr); }
    void SAL_CALL startElement(const OUString& name,const Reference<XAttributeList>& a) override {
        events.push_back(name);
        attrs.push_back(a);
    }
    void SAL_CALL endElement(const OUString& name) override { events.push_back(u"/"_ustr + name); }
    void SAL_CALL characters(const OUString& text) override {
        if (fail) throw css::uno::RuntimeException();
        events.push_back(text);
    }
    void SAL_CALL ignorableWhitespace(const OUString&) override { assert(false); }
    void SAL_CALL processingInstruction(const OUString&,const OUString&) override { assert(false); }
    void SAL_CALL setDocumentLocator(const Reference<XLocator>&) override { assert(false); }
};

int main() {
    SfxDocumentMetaData doc;
    MetaExtras251 extra;
    Namespaces ns{{u"dc"_ustr,s_nsDC},{u"office"_ustr,s_nsODF},{u"meta"_ustr,s_nsODFMeta}};
    rtl::Reference<Capture> out = new Capture;
    auto reject = [&](const Namespaces& names) {
        assert(!doc.stream251(out,names,extra) && out->events.empty());
    };
    reject({});
    reject({{u"office"_ustr,s_nsODF}});
    for (const auto& prefix : {u"dc"_ustr,u"office"_ustr,u"meta"_ustr,u"xml"_ustr,u"z:x"_ustr}) {
        reject(comphelper::concatSequences(ns,Namespaces{{prefix,s_nsDC}}));
    }
    extra.links[2].second.emplace_back(u"xlink:show"_ustr,u"new"_ustr);
    reject(ns);
    extra.links[2].second.clear();
    doc.m_xDoc = out;
    reject(ns);
    doc.m_xDoc.clear();
    assert(!doc.m_savedNS251.hasElements());
    doc.m_pending251 = std::make_unique<PendingMeta251>();
    auto& p = *doc.m_pending251;
    p.set(u"dc:title"_ustr,u"A & B"_ustr);
    p.replaceStatistics({{u"meta:page-count"_ustr,u"7"_ustr},{u"meta:page-count"_ustr,u"9"_ustr}});
    out->fail = true;
    try { doc.stream251(out,ns,extra); assert(false); } catch (const css::uno::RuntimeException&) {}
    assert(doc.m_savedNS251==ns && p.elements.size()==2);
    out = new Capture;
    reject(comphelper::concatSequences(ns,Namespaces{{u"other"_ustr,u"extra"_ustr}}));
    for (int i=0; i<2; ++i) {
        auto title = i ? u"Edited"_ustr : u"A & B"_ustr;
        p.set(u"dc:title"_ustr,title);
        out = new Capture;
        assert(doc.stream251(out,ns,extra));
        assert((out->events==std::vector<OUString>{u"start"_ustr,u"office:document-meta"_ustr,
            u"office:meta"_ustr,u"dc:title"_ustr,title,u"/dc:title"_ustr,
            u"meta:document-statistic"_ustr,u"/meta:document-statistic"_ustr,
            u"/office:meta"_ustr,u"/office:document-meta"_ustr,u"end"_ustr}));
        assert(out->attrs.size()==4 && out->attrs[0]->getLength()==4);
        assert(out->attrs[0]->getValueByName(u"office:version"_ustr)==u"1.0");
        assert(out->attrs[0]->getValueByName(u"xmlns:dc"_ustr)==s_nsDC);
        assert(out->attrs[3]->getLength()==1);
        assert(out->attrs[3]->getValueByName(u"meta:page-count"_ustr)==u"9");
    }
    doc.m_savedNS251 = {};
    out = new Capture;
    extra.user.first = PendingMeta251::List{u"bonjour"_ustr, u""_ustr};
    extra.user.second = {{{u"meta:name"_ustr,u"custom"_ustr}},
                         {{u"meta:name"_ustr,u"empty"_ustr}}};
    extra.links[0].second.emplace_back(u"xlink:href"_ustr,u"template.ott"_ustr);
    extra.links[2].second.emplace_back(u"xlink:show"_ustr,u"new"_ustr);
    reject(ns);
    auto full = comphelper::concatSequences(ns,Namespaces{{u"xlink"_ustr,OUString(s_nsXLink)}});
    extra.user.first.getArray()[0] = u"two\nlines"_ustr;
    reject(full);
    extra.user.first.getArray()[0] = u"bonjour"_ustr;
    p.setList(u"meta:keyword"_ustr,{u"A"_ustr,u""_ustr,u"A"_ustr});
    auto detached = p.list(u"meta:keyword");
    detached.getArray()[0] = u"edit"_ustr;
    assert(doc.stream251(out,full,extra));
    assert(out->attrs.size()==11);
    assert(out->events[9]==u"A" && out->events[12].isEmpty() && out->events[15]==u"A");
    assert(out->attrs[7]->getValueByName(u"meta:name"_ustr)==u"custom");
    assert(out->attrs[8]->getValueByName(u"meta:name"_ustr)==u"empty");
    assert(out->attrs[9]->getValueByName(u"xlink:href"_ustr)==u"template.ott");
    assert(out->attrs[10]->getValueByName(u"xlink:show"_ustr)==u"new");
    puts("SAX metadata, lists, custom fields, links, retained attributes, namespaces, rejection, exception, retry and repeat save passed");
}
