// SPDX-License-Identifier: MPL-2.0
// Installed menu SAX events, with independent expected IDs generated from XML.
// Count real allocation requests. Live bytes describe this host's ASan allocator.
extern "C" std::size_t __sanitizer_get_current_allocated_bytes();
static thread_local unsigned requests;
extern "C" __attribute__((no_sanitize_address)) void __sanitizer_malloc_hook(
    const volatile void*, std::size_t)
{
    ++requests;
}

#ifndef MENU_UPSTREAM
#include "command-index251.hxx"
#include <com/sun/star/container/XNameAccess.hpp>
namespace framework
{
constexpr OUStringLiteral aCmdHelpMenu = u".uno:HelpMenu";
constexpr OUStringLiteral aSpecialWindowCommand = u".uno:WindowList";
constexpr OUStringLiteral aCmdToolsMenu = u".uno:ToolsMenu";
static bool allow, addons;
static unsigned policyCalls;
static unsigned resolutions, alive, flagQueries;
static bool localProvider = true, missing, indexed = true;
class Labels251 final : public cppu::WeakImplHelper<css::container::XNameAccess>
{
public:
    Labels251() { ++alive; }
    ~Labels251() override { --alive; }
    css::uno::Type SAL_CALL getElementType() override { return {}; }
    sal_Bool SAL_CALL hasElements() override { return true; }
    css::uno::Sequence<OUString> SAL_CALL getElementNames() override { return {}; }
    sal_Bool SAL_CALL hasByName(const OUString&) override { return true; }
    css::uno::Any SAL_CALL getByName(const OUString& name) override
    {
        if (name == "menu-test")
        {
            ++resolutions;
            if (missing) throw css::uno::RuntimeException();
            return css::uno::Any(css::uno::Reference<css::container::XNameAccess>(new Labels251));
        }
        assert(!indexed);
        css::uno::Sequence<css::beans::PropertyValue> values(1);
        values.getArray()[0].Name = "IsExperimental";
        values.getArray()[0].Value <<= true;
        return css::uno::Any(values);
    }
};
bool localCommands251(css::container::XNameAccess*) { return localProvider; }
std::optional<bool> commandFlag251(css::uno::XInterface*, const OUString& cmd, SstCommandCatalog::Flag)
{
    ++policyCalls;
    ++flagQueries;
    if (!indexed) return std::nullopt;
    return cmd.startsWith(".uno:Open") || cmd == ".uno:TemplateMenu";
}
namespace vcl::CommandInfoProvider
{
using namespace css;
using namespace css::uno;
static Reference<container::XNameAccess> GetCommandDescription() { return new Labels251; }
#include "policy251.inc"

void testProvider251()
{
    css::uno::Reference<css::uno::XInterface> state;
    auto query = [&] { return menuExperimental251(u".uno:Save"_ustr, u"menu-test"_ustr, state); };
    missing = true;
    assert(!query() && !state.is() && !alive);
    missing = false;
    localProvider = false;
    assert(!query() && !query() && !state.is() && !alive && resolutions == 3);
    localProvider = true;
    assert(!query() && !query() && state.is() && alive == 1 && resolutions == 4);
    indexed = false;
    assert(query() && !state.is() && !alive && resolutions == 5);
    indexed = true;
}
namespace officecfg::Office::Common::Misc
{
struct ExperimentalMode { static bool get() { return allow; } };
struct OfferSafeMode { static bool get() { ++policyCalls; return allow; } };
}
struct AddonMenuManager { static bool HasAddonMenuElements() { return addons; } };
#include "check-menu-calls251.inc"
#include "plan251.inc"
}
#endif

namespace
{
struct Node
{
    const char *id, *tokens;
    sal_Int16 style;
    bool menu, popup;
    sal_uInt16 filtered, end, afterFiltered;
};
#include "fixtures251.inc"

void saxRows(const Reference<XDocumentHandler>& r, const Node* nodes, unsigned start, unsigned end)
{
    for (auto i = start; i < end; i = nodes[i].end)
    {
        const auto& n = nodes[i];
        const auto& tag = n.menu ? ELEMENT_MENU : *n.id ? ELEMENT_MENUITEM : ELEMENT_MENUSEPARATOR;
        Reference<XAttributeList> attr;
        if (*n.id)
            attr.set(new Attributes(OUString::fromUtf8(n.id), OUString::fromUtf8(n.tokens)));
        r->startElement(tag, attr);
        if (n.popup)
        {
            r->startElement(ELEMENT_MENUPOPUP, {});
            saxRows(r, nodes, i + 1, n.end);
            r->endElement(ELEMENT_MENUPOPUP);
        }
        r->endElement(tag);
    }
}

void verifyRows(const Access& rows, const Node* nodes, unsigned start, unsigned end,
                sal_uInt16& next, bool filtered, bool direct)
{
    sal_Int32 index = 0;
    for (auto i = start; i < end; i = nodes[i].end)
    {
        const auto& n = nodes[i];
        if (filtered && !n.filtered)
            continue;
        assert(next == (filtered ? n.filtered : i + 1));
        ++next;
        const auto cmd = OUString::fromUtf8(n.id);
        auto fields = props(rows, index);
        Access child;
        if (*n.id)
        {
            assert(fields.getLength() == 6 && fields[0].Value == Any(cmd));
            assert(fields[1].Value == Any(OUString()) && fields[3].Value == Any(OUString()));
            assert(fields[4].Value == Any(n.style) && fields[5].Value == Any(ItemType::DEFAULT));
            child = sub(rows, index);
        }
        else
            assert(fields.getLength() == 1 && fields[0].Value == Any(ItemType::SEPARATOR_LINE));
        assert(child.is() == n.menu);
#ifndef MENU_UPSTREAM
        if (direct)
        {
            OUString actual, label;
            Access nested;
            sal_Int16 style = -1;
            bool separator = false;
            assert(menuRead251(rows, index, actual, nested, label, style, separator));
            assert(actual == cmd && label.isEmpty() && nested == child);
            assert(style == n.style && separator == !*n.id);
        }
#endif
        if (n.menu)
            verifyRows(child, nodes, i + 1, n.end, next, filtered, true);
        ++index;
    }
    assert(index == rows->getCount());
}

#ifndef MENU_UPSTREAM
void compareCalls(const Container& root, bool filtered, bool hasAddons)
{
    allow = !filtered;
    addons = hasAddons;
    Menu eager, planned;
    MenuPlan251 plan;
    const auto module = u"menu-test"_ustr;
    sal_uInt16 first = 1, next = 1;
    MenuPlan251::fill(first, &eager, module, root, {}, nullptr, false);
    MenuPlan251::fill(next, &planned, module, root, {}, &plan, false);
    assert(first == next && !plan.pending.empty());
    allow = !allow;
    const auto frozenCalls = policyCalls;
    unsigned opened = 0;
    for (auto it = planned.entries.rbegin(); it != planned.entries.rend(); ++it)
    {
        auto snapshot = plan.take(it->id);
        if (!snapshot.is())
            continue;
        assert(it->child->GetItemCount() == 0);
        MenuPlan251::open(it->child, module, snapshot, {});
        if (it->child->GetItemCount())
            reject<css::uno::RuntimeException>([&] {
                MenuPlan251::open(it->child, module, snapshot, {});
            });
        ++opened;
    }
    assert(opened == plan.pending.size() && frozenCalls == policyCalls);
    eager.compare(planned);
}

void schedule(const Container& root, const Node* nodes, unsigned count, bool filtered,
              bool hasAddons, bool activate)
{
    allow = !filtered;
    addons = hasAddons;
    MenuPlan251 plan;
    sal_uInt16 next = 1;
    std::vector<unsigned> deferred;
    sal_Int32 index = 0;
    deferred.reserve(root->getCount());
    css::uno::Reference<css::uno::XInterface> shared;
    const auto initial = resolutions;
    const auto flags = flagQueries;
    const auto planCalls = requests;
    const auto before = __sanitizer_get_current_allocated_bytes();
    for (unsigned i = 0; i < count; i = nodes[i].end)
    {
        const auto& n = nodes[i];
        const auto cmd = OUString::fromUtf8(n.id);
        const auto child = sub(root, index++);
        assert(menuCompact251(child));
        assert(next == (filtered ? n.filtered : i + 1));
        const auto parent = next++;
        const sal_uInt16 after = filtered ? n.afterFiltered : n.end + 1;
        const bool dynamic = cmd == ".uno:HelpMenu" || cmd == ".uno:WindowList"
                             || (hasAddons && cmd == ".uno:ToolsMenu");
        auto prior = resolutions;
        const bool reserved = plan.reserve(next, child, u"menu-test"_ustr, cmd, &shared);
        assert(reserved != dynamic);
        assert(alive == unsigned(shared.is()) && resolutions - prior <= 1);
        if (reserved)
            deferred.push_back(i);
        else
        {
            assert(next == parent + 1 && !plan.take(parent).is());
            // Exercise the same production filter independently on excluded
            // cascades (including Help/SafeMode) without adding them to the plan.
            if (!activate)
            {
                next = after;
                continue;
            }
            auto copy = menuSnapshot251(child, next);
            auto last = reserveRows251(copy, u"menu-test"_ustr, next, shared);
            verifyRows(copy, nodes, i + 1, n.end, next, filtered, true);
            assert(next == last);
        }
        assert(next == after);
    }
    assert(shared.is() && resolutions == initial + 1);
    shared.clear();
    assert(!alive);
    assert(!deferred.empty() && plan.pending.size() == deferred.size());
    if (!activate)
    {
        auto retained = __sanitizer_get_current_allocated_bytes() - before;
        assert(resolutions > initial && flagQueries - flags > resolutions - initial);
        std::printf("  indexed provider: %u flag requests, %u module resolutions\n",
                    flagQueries - flags, resolutions - initial);
        std::printf("  plan allocations: %u\n", requests - planCalls);
        std::printf("  unused plan: %zu deferred, %zu extra live bytes\n",
                    deferred.size(), retained);
        return;
    }
    allow = !allow;
    addons = !addons;
    const auto frozenCalls = policyCalls;
    for (auto it = deferred.rbegin(); it != deferred.rend(); ++it)
    {
        const auto i = *it;
        const auto& n = nodes[i];
        const auto parent = filtered ? n.filtered : i + 1;
        auto snapshot = plan.take(parent);
        assert(snapshot.is() && !plan.take(parent).is());
        for (int pass = 0; pass < 2; ++pass)
        {
            auto id = menuFirst251(snapshot);
            assert(id == parent + 1);
            verifyRows(snapshot, nodes, i + 1, n.end, id, filtered, true);
            assert(id == (filtered ? n.afterFiltered : n.end + 1));
        }
    }
    for (const auto& p : plan.pending)
        assert(!p.is());
    assert(frozenCalls == policyCalls);
}
#endif

template<std::size_t N> void installed(const char* module, const Node (&nodes)[N])
{
    const auto before = __sanitizer_get_current_allocated_bytes();
    const auto calls = requests;
    Container root(new RootItemContainer);
    {
        Reference<XDocumentHandler> r(new OReadMenuDocumentHandler(root));
        r->startDocument();
        r->startElement(ELEMENT_MENUBAR, {});
        saxRows(r, nodes, 0, N);
        r->endElement(ELEMENT_MENUBAR);
        r->endDocument();
    }
    const auto saxCalls = requests - calls;
    const auto retained = __sanitizer_get_current_allocated_bytes() - before;
    std::printf("%s %zu rows: %zu live bytes, %u SAX allocation requests\n",
                module, N, retained, saxCalls);
    sal_uInt16 next = 1;
    verifyRows(root, nodes, 0, N, next, false, false);
    assert(next == N + 1);
#ifndef MENU_UPSTREAM
#ifdef MENU_STOCK
    std::ifstream xml(std::string(std::getenv("SST_MENU_MODULES")) + "/" + module
                      + "/menubar/menubar.xml", std::ios::binary);
    assert(xml);
    std::string input{std::istreambuf_iterator<char>(xml), std::istreambuf_iterator<char>()};
    auto open = [&]() {
        return Reference<css::io::XInputStream>(new comphelper::MemoryInputStream(
            reinterpret_cast<const sal_Int8*>(input.data()), input.size()));
    };
    for (size_t offset : {size_t(0),input.size()/2,input.size()-1})
    {
        input[offset] ^= 1;
        auto custom = open();
        assert(!stockMenu251(custom).is());
        assert(Reference<css::io::XSeekable>(custom,UNO_QUERY_THROW)->getPosition()==0);
        input[offset] ^= 1;
    }
    auto stream = open();
    stream->skipBytes(1);
    assert(!stockMenu251(stream).is());
    Reference<css::io::XSeekable> seek(stream,UNO_QUERY_THROW);
    assert(seek->getPosition()==1);
    seek->seek(0);
    auto initial = __sanitizer_get_current_allocated_bytes();
    auto callsBefore = requests;
    Container compiled(stockMenu251(stream),UNO_QUERY_THROW);
    auto live = __sanitizer_get_current_allocated_bytes() - initial;
    auto allocations = requests - callsBefore;
    std::printf("%s compiled: %zu live bytes, %u allocations\n", module,live,allocations);
    assert(live<retained && allocations<saxCalls && seek->getPosition()==seek->getLength());
    // Snapshot and filter before opening any descendants. Subsequent
    // edits must preserve identities already handed out to UNO clients.
    schedule(compiled, nodes, N, true, false, true);
    {
        auto editable = Container(stockMenu251(open()), UNO_QUERY_THROW);
        bool tested = false;
        sal_Int32 top = 0;
        for (unsigned i = 0; i < N && !tested; i = nodes[i].end, ++top)
        {
            auto parent = sub(editable, top);
            sal_Int32 index = 0;
            for (unsigned j = i+1; j < nodes[i].end; j = nodes[j].end, ++index)
            {
                if (!nodes[j].menu || nodes[j].end == j+1)
                    continue;
                auto beforeEdit = menuSnapshot251(parent, 1);
                auto child = sub(parent, index);
                const auto count = child->getCount();
                assert(count && sub(parent, index) == child);
                child->removeByIndex(0);
                auto afterEdit = menuSnapshot251(parent, 1);
                assert(sub(beforeEdit, index)->getCount() == count);
                assert(sub(afterEdit, index)->getCount() == count-1);
                parent->insertByIndex(0, Any(props(parent,index)));
                assert(sub(parent, index+1) == child);
                parent->removeByIndex(0);
                assert(sub(parent, index) == child);
                auto copy = sub(beforeEdit,index);
                reject<css::uno::RuntimeException>([&] {copy->removeByIndex(0);});
                assert(sub(beforeEdit,index) == copy);
                tested = true;
                break;
            }
        }
        assert(tested);
    }
    next = 1;
    verifyRows(compiled, nodes, 0, N, next, false, false);
    assert(next==N+1);
    auto original = sub(compiled,0);
    auto frozen = menuSnapshot251(original,1);
    auto size = original->getCount();
    original->removeByIndex(0);
    assert(frozen->getCount()==size && original->getCount()==size-1);
    seek->seek(0);
    root.set(stockMenu251(stream),UNO_QUERY_THROW);
    assert(sub(root,0)->getCount()==size);
#endif
    schedule(root, nodes, N, false, false, false);
    schedule(root, nodes, N, true, false, false);
    for (bool filtered : { false, true })
        for (bool hasAddons : { false, true })
        {
            schedule(root, nodes, N, filtered, hasAddons, true);
            compareCalls(root, filtered, hasAddons);
        }
    next = 1;
    verifyRows(root, nodes, 0, N, next, false, false);
    assert(next == N + 1 && nodes[N - 1].afterFiltered < next);
    MenuPlan251 invalid;
    sal_uInt16 id = SAL_MAX_UINT16;
    reject<css::uno::RuntimeException>([&] {
        invalid.reserve(id, sub(root, 0), u"menu-test"_ustr, u".uno:PickList"_ustr, nullptr);
    });
    assert(id == SAL_MAX_UINT16 && invalid.pending.empty());
#endif
}

void installedMenus()
{
    // Warm just the shared UNO type machinery in both binaries.
    feed(Container(new RootItemContainer), u".uno:Open"_ustr);
    installed("swriter", swriter);
    installed("scalc", scalc);
    installed("sdraw", sdraw);
#ifndef MENU_UPSTREAM
    std::puts("menus: eager/deferred calls, XML preorder IDs, styles, reverse, repeat, unused, policy/add-ons and overflow passed");
#endif
}
}
