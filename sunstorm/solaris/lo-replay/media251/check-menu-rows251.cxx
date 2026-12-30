// SPDX-License-Identifier: MPL-2.0
// Built with the real framework SAX reader and the native UNO libraries.
#include <cassert>
#include <com/sun/star/frame/XDispatchProvider.hpp>
#include <cstdio>
#include <uielement/constitemcontainer.hxx>
#include <com/sun/star/xml/sax/XAttributeList.hpp>
#include <cppuhelper/bootstrap.hxx>
#include <com/sun/star/lang/XComponent.hpp>
#include <com/sun/star/lang/XMultiServiceFactory.hpp>
#include <com/sun/star/lang/XMultiComponentFactory.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>
#ifdef MENU_UPSTREAM
#include <uielement/rootitemcontainer.hxx>
#include "upstream.cxx"
#else
#ifdef MENU_STOCK
#include <comphelper/seqstream.hxx>
#include <fstream>
#include <iterator>
#endif
#include "reader.cxx"
#endif

using namespace framework;
#ifndef MENU_UPSTREAM
void menuExclude251(const Reference<XIndexAccess>& rows, sal_Int32 index)
{
    // In this fixture only the last sibling has descendants. Its first
    // three policy calls are therefore the three physical siblings.
    rows->getByIndex(index);
    static sal_Int32 position;
    position = index;
    Reference<css::uno::XInterface> policy;
    menuReserve251(rows, {}, 1, policy,
        [](const OUString&, const OUString&, Reference<css::uno::XInterface>&) {
            return position-- != 0;
        });
}

#endif


namespace
{
class Attributes final : public cppu::WeakImplHelper<XAttributeList>
{
    OUString id, style;
    bool fixture = false;

public:
    explicit Attributes(OUString command) : id(std::move(command)) {}
    Attributes(OUString command, OUString tokens)
        : id(std::move(command)), style(std::move(tokens)), fixture(true) {}
    sal_Int16 SAL_CALL getLength() override { return fixture ? (style.isEmpty() ? 1 : 2) : 4; }
    OUString SAL_CALL getNameByIndex(sal_Int16 i) override
    {
        switch (i)
        {
            case 0: return ATTRIBUTE_ID;
            case 1: return fixture ? ATTRIBUTE_STYLE : ATTRIBUTE_LABEL;
            case 2: return ATTRIBUTE_HELPID;
            default: return ATTRIBUTE_STYLE;
        }
    }
    OUString SAL_CALL getTypeByIndex(sal_Int16) override { return {}; }
    OUString SAL_CALL getTypeByName(const OUString&) override { return {}; }
    OUString SAL_CALL getValueByIndex(sal_Int16 i) override
    {
        switch (i)
        {
            case 0: return id;
            case 1: return fixture ? style : u"~Open…"_ustr;
            case 2: return u"help-id"_ustr;
            default: return u"text+image+radio"_ustr;
        }
    }
    OUString SAL_CALL getValueByName(const OUString&) override { return {}; }
};

using Access = Reference<XIndexAccess>;
using Container = Reference<XIndexContainer>;

Sequence<PropertyValue> props(const Access& x, sal_Int32 i)
{
    Sequence<PropertyValue> result;
    assert(x->getByIndex(i) >>= result);
    return result;
}

Container sub(const Access& x, sal_Int32 i)
{
    Container item;
    assert(props(x, i)[2].Value >>= item);
    return item;
}

template<typename E, typename F> void reject(F f)
{
    try { f(); }
    catch (const E&) { return; }
    assert(false);
}

void feed(const Container& root, const OUString& id)
{
    Reference<XDocumentHandler> r(new OReadMenuDocumentHandler(root));
    Reference<XAttributeList> attr(new Attributes(id));
    r->startDocument();
    r->startElement(ELEMENT_MENUBAR, {});
    r->startElement(ELEMENT_MENU, attr);
    r->startElement(ELEMENT_MENUPOPUP, {});
    r->startElement(ELEMENT_MENUITEM, attr);
    r->endElement(ELEMENT_MENUITEM);
    r->startElement(ELEMENT_MENUSEPARATOR, {});
    r->endElement(ELEMENT_MENUSEPARATOR);
    r->startElement(ELEMENT_MENU, attr);
    r->startElement(ELEMENT_MENUPOPUP, {});
    r->startElement(ELEMENT_MENUITEM, attr);
    r->endElement(ELEMENT_MENUITEM);
    r->endElement(ELEMENT_MENUPOPUP);
    r->endElement(ELEMENT_MENU);
    r->endElement(ELEMENT_MENUPOPUP);
    r->endElement(ELEMENT_MENU);
    r->endElement(ELEMENT_MENUBAR);
    r->endDocument();
}
}

#ifdef MENU_INSTALLED
#include "check-menu-model251.inc"
#endif

#ifndef MENU_UPSTREAM
static void commandStorage()
{
    ShareableMutex mutex;
    auto* rows = new MenuRows251(mutex);
    Container live(rows);
    std::vector<OUString> names{u".uno:LongNameForPolicy"_ustr, u"X"_ustr, u"ExpandedAgain"_ustr,
                                u"資料"_ustr, OUString(u"abc\\0def", 7), OUString(),
                                OUString::fromUtf8(std::string(512, 'A'))};
    for (unsigned i = 0; i < 150; ++i)
        names.push_back(OUString::fromUtf8(std::string(477, char('A'+i%26))));
    for (auto const& id : names)
        rows->append(id, {}, {}, {}, 0, false);
    auto copy = menuSnapshot251(live, 1);
    static std::vector<OUString> retained;
    Reference<css::uno::XInterface> policy;
    auto keep = [](const OUString& id, const OUString&, Reference<css::uno::XInterface>&) {
        retained.push_back(id);
        return true;
    };
    assert(menuReserve251(copy, {}, 1, policy, keep)==names.size()+1);
    assert(names==retained);
    retained.clear();
    live->removeByIndex(0);
    rows->append(u"tail"_ustr, {}, {}, {}, 0, false);
    for (sal_Int32 i = 0; i < copy->getCount(); ++i)
    {
        assert(props(copy,i)[0].Value==Any(names[i]));
        assert(props(live,i)[0].Value==Any(i+1==live->getCount() ? u"tail"_ustr : names[i+1]));
    }
}

static void exercise()
{
    commandStorage();
    const OUString id = u".uno:Open"_ustr;
    Container root(new RootItemContainer);
    feed(root, id);
    assert(root->getCount() == 1);
    Container live = sub(root, 0);
    assert(live == sub(root, 0) && live->getCount() == 3);
    Access quick(new ConstItemContainer(root, true));
    assert(live == sub(quick, 0));
    Access writable(new RootItemContainer(quick));
    assert(sub(writable, 0) != live && sub(writable, 0)->getCount() == 3);
    assert(!menuCompact251(root) && !menuSnapshot251(root, 1).is());
    assert(menuCompact251(live) && menuFirst251(live) == 0);
    assert(live->getElementType() == cppu::UnoType<Sequence<PropertyValue>>::get());
    auto leaf = props(live, 0);
    auto parent = props(root, 0);
    assert(leaf.getLength() == 6 && parent.getLength() == 6 && !sub(live, 0).is());
    for (sal_Int32 i = 0; i < 6; ++i)
    {
        assert(leaf[i].Name == parent[i].Name && leaf[i].Handle == parent[i].Handle);
        assert(leaf[i].State == parent[i].State);
        assert(leaf[i].Value.getValueType() == parent[i].Value.getValueType());
        if (i != 2)
            assert(leaf[i].Value == parent[i].Value);
    }
    assert(leaf[0].Name == "CommandURL" && leaf[1].Name == "HelpURL"
           && leaf[2].Name == "ItemDescriptorContainer" && leaf[3].Name == "Label"
           && leaf[4].Name == "Style" && leaf[5].Name == "Type");
    assert(leaf[1].Value == Any(u"help-id"_ustr));
    assert(props(live, 1).getLength() == 1 && props(live, 1)[0].Name == "Type");
    assert(props(live, 1)[0].Value == Any(css::ui::ItemType::SEPARATOR_LINE));

    css::uno::Reference<css::uno::XInterface> state;
    auto keep = [](const OUString&, const OUString&, css::uno::Reference<css::uno::XInterface>&) { return true; };
    reject<css::uno::RuntimeException>([&] { menuReserve251(root, {}, 1, state, keep); });
    reject<css::uno::RuntimeException>([&] { menuReserve251(live, {}, 1, state, keep); });
    auto full = menuSnapshot251(live, 1);
    assert(menuReserve251(full, {}, 1, state, keep) == 5);
    reject<css::uno::RuntimeException>([&] { menuReserve251(full, {}, SAL_MAX_UINT16-3, state, keep); });
    assert(menuReserve251(full, {}, SAL_MAX_UINT16-4, state, keep) == SAL_MAX_UINT16);
    // All combinations of a leaf, a separator and a nested menu.
    // Filtering twice uses visible indices, including on a frozen copy.
    for (unsigned mask = 0; mask != 8; ++mask)
    {
        Access subset = menuSnapshot251(live, 7);
        static unsigned hidden;
        hidden = mask;
        sal_uInt16 expected = 7;
        for (sal_Int32 i = 0; i != 3; ++i)
            if (!(mask & (1u << i)))
                expected += i == 2 ? 2 : 1;
        const auto filter = [](const OUString&, const OUString&, Reference<css::uno::XInterface>&) {
            const bool include = (hidden & 1) == 0;
            hidden >>= 1;
            return include;
        };
        assert(menuReserve251(subset, {}, 7, state, filter) == expected);
        Access copy = menuSnapshot251(subset, 9);
        assert(copy.is() && menuFirst251(copy) == 9);
        assert(menuReserve251(subset, {}, 7, state, keep) == expected);
        assert(menuReserve251(copy, {}, 9, state, keep) == expected + 2);
        sal_Int32 visible = 0;
        for (sal_Int32 i = 0; i != 3; ++i)
        {
            if (mask & (1u << i))
                continue;
            auto fields = props(copy, visible);
            assert(fields.getLength() == (i == 1 ? 1 : 6));
            if (i == 2)
            {
                // Each preceding visible row has already been removed
                // from subset. Only the independent copy keeps its indices.
                assert(sub(copy, visible) != sub(subset, 0));
                assert(props(sub(copy, visible), 0)[0].Value == Any(id));
            }
            menuExclude251(subset, 0);
            ++visible;
        }
        assert(!subset->hasElements() && subset->getCount() == 0);
        assert(copy->getCount() == visible && live->getCount() == 3);
        reject<IndexOutOfBoundsException>([&] { copy->getByIndex(visible); });
    }
    Access view = menuSnapshot251(live, 57);
    Access second = menuSnapshot251(live, 17);
    assert(menuFirst251(view) == 57 && menuFirst251(second) == 17);
    OUString cmd, label;
    sal_Int16 style = 0;
    bool sep = true;
    Access child;
    assert(menuRead251(view, 2, cmd, child, label, style, sep));
    assert(cmd == id && label == u"~Open…"_ustr && !sep);
    assert(style == (ItemStyle::TEXT | ItemStyle::ICON | ItemStyle::RADIO_CHECK));
    assert(child.is() && menuFirst251(child) == 0 && child == sub(view, 2));
    assert(child != sub(live, 2) && sub(view, 2) != sub(second, 2));
    assert(menuRead251(view, 1, cmd, child, label, style, sep));
    assert(sep && cmd.isEmpty() && label.isEmpty() && style == 0 && !child.is());
    menuExclude251(view, 1);
    menuExclude251(view, 0);
    assert(view->getCount() == 1 && second->getCount() == 3 && live->getCount() == 3);
    // Filtering changed only this view. Its optional descriptor still
    // has both strings, and an unlabelled separator clears prior output.
    assert(props(view, 0)[1].Value == Any(u"help-id"_ustr));
    assert(props(view, 0)[3].Value == Any(u"~Open…"_ustr));
    label = u"old label"_ustr;
    assert(menuRead251(second, 1, cmd, child, label, style, sep) && sep && label.isEmpty());
    auto nested = sub(view, 0);
    assert(nested->hasElements() && nested->getCount() == 1);
    auto original = sub(live, 2);
    Sequence<PropertyValue> edit{comphelper::makePropertyValue(u"Extension"_ustr, sal_Int32(72))};
    edit.getArray()[0].Handle = 51;
    original->replaceByIndex(0, Any(edit));
    assert(props(original, 0)[0].Handle == 51 && props(original, 0)[0].Value == Any(sal_Int32(72)));
    assert(props(nested, 0)[0].Value == Any(id));
    assert(!menuCompact251(original) && !menuSnapshot251(live, 1).is());
    cmd = u"untouched"_ustr;
    assert(!menuRead251(original, 0, cmd, child, label, style, sep) && cmd == u"untouched"_ustr);
    live->removeByIndex(2);
    assert(view->getCount() == 1 && sub(second, 2)->getCount() == 1);
    live->insertByIndex(0, Any(edit));
    live->insertByIndex(3, Any(Sequence<PropertyValue>()));
    assert(live->getCount() == 4 && !menuCompact251(live) && props(live, 3).getLength() == 0);
    assert(props(live, 0)[0].Handle == 51 && props(live, 1)[0].Value == Any(id));
    reject<IllegalArgumentException>([&] { live->insertByIndex(-1, Any(sal_Int32(1))); });
    reject<IllegalArgumentException>([&] { live->replaceByIndex(4, Any()); });
    reject<IndexOutOfBoundsException>([&] { live->insertByIndex(5, Any(edit)); });
    reject<IndexOutOfBoundsException>([&] { live->replaceByIndex(-1, Any(edit)); });
    reject<IndexOutOfBoundsException>([&] { live->removeByIndex(4); });
    reject<IndexOutOfBoundsException>([&] { view->getByIndex(-1); });
    reject<IndexOutOfBoundsException>([&] { menuExclude251(view, 1); });
    reject<css::uno::RuntimeException>([&] { menuExclude251(live, 0); });
    reject<css::uno::RuntimeException>([&] { nested->removeByIndex(0); });
    reject<css::uno::RuntimeException>([&] { nested->replaceByIndex(0, Any(edit)); });
    reject<css::uno::RuntimeException>([&] { nested->insertByIndex(0, Any(edit)); });
    assert(nested->hasElements() && nested->getCount() == 1 && props(nested, 0)[0].Value == Any(id));
    reject<SAXException>([&] { feed(Container(new RootItemContainer), {}); });
    // Standalone popups retain the original factory's child implementation.
    Container popup(new RootItemContainer);
    Reference<XDocumentHandler> reader(new OReadMenuDocumentHandler(popup));
    reader->startDocument();
    reader->startElement(ELEMENT_MENUPOPUP, {});
    reader->startElement(ELEMENT_MENU, Reference<XAttributeList>(new Attributes(id)));
    reader->endElement(ELEMENT_MENU);
    reader->endElement(ELEMENT_MENUPOPUP);
    reader->endDocument();
    assert(popup->getCount() == 1 && sub(popup, 0).is() && !menuCompact251(sub(popup, 0)));
    std::puts("menu rows: SAX descriptors, shared children, nested snapshots, edits and exceptions passed");
}
#endif

int main()
{
    auto context = cppu::defaultBootstrap_InitialComponentContext();
    comphelper::setProcessServiceFactory(
        Reference<XMultiServiceFactory>(context->getServiceManager(), UNO_QUERY_THROW));
#ifdef MENU_INSTALLED
#ifndef MENU_UPSTREAM
    framework::testProvider251();
#endif
    installedMenus();
#endif
#ifndef MENU_UPSTREAM
    exercise();
#endif
    comphelper::setProcessServiceFactory({});
    Reference<XComponent>(context, UNO_QUERY_THROW)->dispose();
}
