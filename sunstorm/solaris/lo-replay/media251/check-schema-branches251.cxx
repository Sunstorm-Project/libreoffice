// SPDX-License-Identifier: MPL-2.0
// Use the actual configuration provider for both cases in one process.
// Customer values, child enumeration order, types and template identities
// must all survive delayed loading, edits to clones and a second traversal.
#include "components.hxx"
#include "setnode.hxx"
#include <cppuhelper/implbase.hxx>
#include <com/sun/star/lang/XMultiComponentFactory.hpp>
#include "data.hxx"
#include "groupnode.hxx"
#include "localizedpropertynode.hxx"
#include "localizedvaluenode.hxx"
#include "propertynode.hxx"
#include <rtl/bootstrap.hxx>
#include <cppuhelper/component_context.hxx>
#include <com/sun/star/uno/XComponentContext.hpp>
#include <cassert>
#include <cstdio>
#include <ctime>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <vector>
#ifdef __linux__
#include <sys/inotify.h>
#include <unistd.h>
#include <cerrno>
#endif

using namespace configmgr;
using Ref = rtl::Reference<Node>;

static unsigned props, groups, leaves;
static void compare(Components& before, Components& after, const Ref& a, const Ref& b)
{
    assert(a.is() && b.is() && a->kind() == b->kind());
    assert(a->getTemplateName() == b->getTemplateName() && a->getLayer() == b->getLayer());
    assert(a->getFinalized() == b->getFinalized() && a->getMandatory() == b->getMandatory());
    assert(a->getDescription() == b->getDescription());
    switch (a->kind())
    {
        case Node::KIND_PROPERTY:
        {
            auto& x = *static_cast<PropertyNode*>(a.get());
            auto& y = *static_cast<PropertyNode*>(b.get());
            assert(x.getStaticType() == y.getStaticType() && x.isNillable() == y.isNillable());
            assert(x.isExtension() == y.isExtension() && x.isModified() == y.isModified());
            assert(x.getValue(before) == y.getValue(after));
            ++props;
            return;
        }
        case Node::KIND_LOCALIZED_VALUE:
            assert(static_cast<LocalizedValueNode*>(a.get())->getValue()
                   == static_cast<LocalizedValueNode*>(b.get())->getValue());
            ++leaves;
            return;
        case Node::KIND_LOCALIZED_PROPERTY:
        {
            auto& x = *static_cast<LocalizedPropertyNode*>(a.get());
            auto& y = *static_cast<LocalizedPropertyNode*>(b.get());
            assert(x.getStaticType() == y.getStaticType() && x.isNillable() == y.isNillable());
            ++props;
            break;
        }
        case Node::KIND_SET:
            assert(static_cast<SetNode*>(a.get())->getDefaultTemplateName()
                   == static_cast<SetNode*>(b.get())->getDefaultTemplateName());
            assert(static_cast<SetNode*>(a.get())->getAdditionalTemplateNames()
                   == static_cast<SetNode*>(b.get())->getAdditionalTemplateNames());
            break;
        case Node::KIND_GROUP:
            assert(static_cast<GroupNode*>(a.get())->isExtensible()
                   == static_cast<GroupNode*>(b.get())->isExtensible());
            ++groups;
            break;
        default:
            assert(false);
    }
    auto& src = a->getMembers();
    auto& dst = b->getMembers();
    auto i = src.begin(), j = dst.begin();
    while (i != src.end())
    {
        assert(j != dst.end() && i->first == j->first);
        compare(before, after, i->second, j->second);
        ++i;
        ++j;
    }
    assert(j == dst.end());
}

static Ref lookup(Components& c, const std::string& path)
{
    std::istringstream input(path);
    std::string kind, component, name;
    input >> kind >> component >> name;
    auto root = OUString::fromUtf8(component);
    auto key = OUString::fromUtf8(name);
    Ref value;
    if (kind == "templates")
        value = c.getTemplate(Data::fullTemplateName(root, key));
    else
    {
        assert(kind == "component");
        value = c.resolvePathRepresentation("/" + root + "/" + key, nullptr, nullptr, nullptr);
    }
    assert(value.is());
    while (input >> name)
    {
        value = value->getMember(OUString::fromUtf8(name));
        assert(value.is());
    }
    return value;
}

static void layers(const char* root)
{
    OUString url = "file://" + OUString::fromUtf8(root);
    rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr, "xcsxcu:" + url + " res:" + url);
}

static size_t live()
{
    size_t n = 0;
    for (auto* page : Pages251<PropertyNode>::pool().index)
        n += page->used;
    return n;
}

using css::uno::Any;
using css::uno::Reference;
using css::uno::Sequence;

class MissingProvider final : public cppu::WeakImplHelper<css::lang::XMultiComponentFactory> {
public:
    std::vector<OUString> requests;
    Reference<css::uno::XInterface> SAL_CALL createInstanceWithContext(
        OUString const& name, Reference<css::uno::XComponentContext> const&) override {
        requests.push_back(name);
        return {};
    }
    Reference<css::uno::XInterface> SAL_CALL createInstanceWithArgumentsAndContext(
        OUString const&, Sequence<Any> const&, Reference<css::uno::XComponentContext> const&) override {
        std::abort();
    }
    Sequence<OUString> SAL_CALL getAvailableServiceNames() override { std::abort(); }
};

static css::uno::Reference<css::uno::XComponentContext> context(MissingProvider* provider)
{
    cppu::ContextEntry_Init entry(u"/singletons/com.sun.star.lang.theServiceManager"_ustr,
        Any(Reference<css::lang::XMultiComponentFactory>(provider)));
    return cppu::createComponentContext(&entry, 1);
}

#include "check-branch-data251.inc"

// Run the same checks against both the inline and sparse layouts.
static void mandatoryLayers251()
{
    for (bool set : {false, true}) {
        Ref node = set ? Ref(new SetNode(1, u"Default"_ustr, u"Template"_ustr))
                       : Ref(new GroupNode(1, true, u"Template"_ustr));
        assert(node->getMandatory() == Data::NO_LAYER);
        node->setLayer(65536);
        node->setFinalized(12);
        node->setDescription(u"description"_ustr);
        for (int layer : {0, 1, 29, 30, 31, 65534, -1, 2, INT_MAX-1}) {
            node->setMandatory(layer);
            Ref copy = node->clone(true);
            assert(copy->getMandatory() == layer && copy->getLayer() == 65536);
            assert(copy->getFinalized() == 12 && copy->getTemplateName() == u"Template");
            copy->setMandatory(Data::NO_LAYER);
            assert(copy->getMandatory() == Data::NO_LAYER && copy->getLayer() == 65536);
            assert(node->getMandatory() == layer && node->getDescription() == u"description");
        }
        node->setDescription(OUString());
        node->setFinalized(Data::NO_LAYER);
        node->setLayer(Data::NO_LAYER);
        assert(node->getMandatory() == INT_MAX-1);
        auto copy = node->clone(false);
        node->setMandatory(Data::NO_LAYER);
        assert(copy->getMandatory() == INT_MAX-1 && copy->getTemplateName().isEmpty());
        assert(node->getMandatory() == Data::NO_LAYER);
    }
}

static void templateCopies251()
{
    rtl::Reference<SetNode> initial(new SetNode(1, u"org.example:Base"_ustr, OUString()));
    assert(initial->isValidTemplate(u"Base"_ustr));
    assert(!initial->isValidTemplate(u"Extra"_ustr));
    auto empty = initial->clone(true);
    initial->getAdditionalTemplateNames().push_back(u"org.example:Extra"_ustr);
    assert(!static_cast<SetNode*>(empty.get())->isValidTemplate(u"Extra"_ustr));
    auto copy = initial->clone(false);
    initial->getAdditionalTemplateNames().clear();
    auto* set = static_cast<SetNode*>(copy.get());
    assert(set->isValidTemplate(u"Base"_ustr));
    assert(set->isValidTemplate(u"Extra"_ustr));
    assert(set->isValidTemplate(u"org.example:Extra"_ustr));
    assert(!set->isValidTemplate(u"org.other:Extra"_ustr));
    assert(!initial->isValidTemplate(u"Extra"_ustr));
}

int main(int argc, char** argv)
try
{
    if (argc == 3 && std::string_view(argv[1]) == "--sets-invalid")
    {
        rtl::Reference<MissingProvider> provider(new MissingProvider);
        layers(argv[2]);
        Components c(context(provider.get()));
        auto history = lookup(c, "component org.openoffice.Office.Common History");
        auto count = live();
        for (int pass = 0; pass < 2; ++pass)
        {
            try { history->getMembers(); assert(false); }
            catch (css::uno::RuntimeException const& ex)
            {
                assert(ex.Message.startsWith("no set name attribute in "));
            }
            assert(live() == count);
        }
        assert(lookup(c, "component org.openoffice.Office.Common Passwords Store")->kind()
               == Node::KIND_SET);
        return 0;
    }
    if (argc == 3 && std::string_view(argv[1]) == "--sets-unused")
    {
        rtl::Reference<MissingProvider> provider(new MissingProvider);
        layers(argv[2]);
        Components c(context(provider.get()));
        assert(provider->requests.empty());
        std::printf("Unused %s properties %zu live host bytes %zu\n",
                    argv[2], live(), __sanitizer_get_current_allocated_bytes());
        return 0;
    }
    if (argc == 6 && std::string_view(argv[1]) == "--sets")
    {
        rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
        layers(argv[2]);
        Components prior(context(left.get()));
        layers(argv[3]);
        Components trial(context(right.get()));
        std::ifstream list(argv[4]);
        size_t count = 0;
        for (std::string path; std::getline(list,path); ++count)
        {
            std::fprintf(stderr, "checking %s\n", path.c_str());
            auto a = lookup(prior, path);
            auto b = lookup(trial, path);
            compare(prior, trial, a, b);
            auto loaded = live();
            assert(lookup(trial, path) == b);
            compare(prior, trial, a, b);
            assert(live() == loaded);
        }
        assert(count == 107 && left->requests == right->requests);
        OUString url = "file://" + OUString::fromUtf8(argv[3]);
        rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
            "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[5]));
        Components edited(context(right.get()));
        for (int pass = 0; pass < 2; ++pass)
        {
            auto node = lookup(edited, "component org.openoffice.Office.Common History PickListSize");
            assert(static_cast<PropertyNode*>(node.get())->getValue(edited) == Any(sal_Int32(43)));
        }
        std::printf("%zu schema groups compared twice including set templates and values\n", count);
        return 0;
    }
    if (argc == 5 && std::string_view(argv[1]) == "--factories")
    {
        rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
        auto read = [](Components& c, bool deferred) {
            auto set = lookup(c, "component org.openoffice.Setup Office Factories");
            auto start = live();
            std::printf("factory initial %zu %zu\n", start, __sanitizer_get_current_allocated_bytes());
            auto writer = set->getMember(u"com.sun.star.text.TextDocument"_ustr);
            assert(writer.is() && start == live());
            auto key = u"ooSetupFactoryDocumentService"_ustr;
            auto field = writer->getMember(key);
            assert(field.is());
            auto loaded = live();
            assert(deferred ? loaded > start : loaded == start);
            assert(field == writer->getMember(key) && live() == loaded);
            std::printf("factory Writer %zu %zu\n", loaded, __sanitizer_get_current_allocated_bytes());
            return set;
        };
        layers(argv[2]);
        Components before(context(left.get()));
        auto prior = read(before, false);
        auto base = live();
        layers(argv[3]);
        Components after(context(right.get()));
        auto current = read(after, true);
        assert(live() - base < base);
        for (int pass = 1; pass <= 2; ++pass) {
            compare(before, after, prior, current);
            assert(groups == 21*pass && props == 357*pass);
        }
        OUString url = "file://" + OUString::fromUtf8(argv[3]);
        rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
            "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[4]));
        Components edited(context(right.get()));
        auto writer = lookup(edited, "component org.openoffice.Setup Office Factories com.sun.star.text.TextDocument");
        auto value = [&](OUString const& key) {
            auto node = writer->getMember(key);
            assert(node.is() && node->kind() == Node::KIND_PROPERTY);
            return static_cast<PropertyNode*>(node.get())->getValue(edited);
        };
        assert(value(u"ooSetupFactoryDefaultFilter"_ustr) == Any(u"Override481"_ustr));
        assert(value(u"ooSetupFactoryDocumentService"_ustr) == Any(u"com.sun.star.text.TextDocument"_ustr));
        assert(left->requests.empty() && right->requests.empty());
        std::puts("Factory identities, fields, overrides and finalized service verified");
        return 0;
    }
#ifdef __linux__
    if (argc == 5 && std::string_view(argv[1]) == "--service-trees")
    {
        rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
        layers(argv[2]);
        Components prior(context(left.get()));
        std::ifstream list(std::string(argv[2]) + "/keys");
        std::vector<std::string> paths;
        for (std::string line; std::getline(list,line);)
            paths.push_back(line);
        assert(paths.size() == 33);
        int events = inotify_init1(IN_NONBLOCK | IN_CLOEXEC);
        assert(events >= 0 && inotify_add_watch(events,argv[3],IN_OPEN) >= 0);
        auto checkOpen = [&](const std::string& expected) {
            unsigned count = 0;
            alignas(inotify_event) char buf[4096];
            for (;;)
            {
                auto n = ::read(events,buf,sizeof buf);
                if (n == -1 && errno == EAGAIN) break;
                assert(n > 0);
                for (ssize_t i = 0; i < n;)
                {
                    auto event = reinterpret_cast<const inotify_event*>(buf+i);
                    assert(!(event->mask & IN_Q_OVERFLOW));
                    if (event->len)
                        for (const auto& path : paths)
                            if (path.starts_with("component ") && path.substr(10)+".tree251" == event->name)
                            {
                                assert(expected == event->name);
                                ++count;
                            }
                    i += sizeof(*event) + event->len;
                }
            }
            assert(expected.empty() ? !count : count == 1);
        };
        layers(argv[3]);
        Components trial(context(right.get()));
        auto read = [](Components& c, const std::string& path) -> Ref {
            if (path.starts_with("templates ")) return lookup(c,path);
            return c.resolvePathRepresentation("/" + OUString::fromUtf8(path.substr(10)),
                                               nullptr, nullptr, nullptr);
        };
        // Only the scratch registry can be modified by this test.
        std::string file = std::string(argv[3]) + "/org.openoffice.Office.Chart.tree251";
        auto saved = file + ".saved";
        assert(std::rename(file.c_str(),saved.c_str()) == 0);
        assert(lookup(trial,"component org.openoffice.Office.Common Misc").is());
        checkOpen({});
        bool failed = false;
        try { read(trial,"component org.openoffice.Office.Chart"); }
        catch (css::uno::Exception const&) { failed = true; }
        assert(std::rename(saved.c_str(),file.c_str()) == 0 && failed);
        std::string last;
        for (const auto& path : paths)
        {
            auto a = read(prior,path);
            auto b = read(trial,path);
            auto key = path.substr(10);
            if (path.starts_with("templates ")) key.resize(key.find(' '));
            checkOpen(key == last ? "" : key + ".tree251");
            last = key;
            compare(prior,trial,a,b);
            assert(b == read(trial,path));
            checkOpen({});
        }
        close(events);
        OUString url = "file://" + OUString::fromUtf8(argv[3]);
        rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
            "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[4]));
        Components edited(context(right.get()));
        auto flag = lookup(edited,"component org.openoffice.Office.Chart ErrorProperties ErrorRectangle");
        assert(static_cast<PropertyNode*>(flag.get())->getValue(edited) == Any(true));
        assert(left->requests.empty() && right->requests.empty());
        std::printf("%zu paths, %u groups and %u properties matched\n",paths.size(),groups,props);
        return 0;
    }
#endif
    if (argc == 3 && std::string_view(argv[1]) == "--invalid-toolbar")
    {
        rtl::Reference<MissingProvider> provider(new MissingProvider);
        layers(argv[2]);
        Components c(context(provider.get()));
        auto modes = lookup(c, "component org.openoffice.Office.UI.ToolbarMode Applications Writer Modes");
        auto bad = modes->getMember(u"Default"_ustr);
        assert(bad.is());
        auto count = live();
        for (int retry = 0; retry != 2; ++retry)
        {
            try { bad->getMembers(); assert(false); }
            catch (css::uno::RuntimeException const&) {}
            assert(live() == count);
        }
        auto other = modes->getMember(u"Single"_ustr);
        assert(other.is() && other->getMember(u"CommandArg"_ustr).is());
        return 0;
    }
    if (argc == 5 && std::string_view(argv[1]) == "--toolbar")
    {
        rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
        auto open = [](Components& c, bool deferred) {
            auto base = std::string("component org.openoffice.Office.UI.ToolbarMode Applications");
            auto start = live();
            auto bytes = __sanitizer_get_current_allocated_bytes();
            auto apps = lookup(c, base);
            auto modes = lookup(c, base + " Writer Modes");
            auto count = live();
            auto retained = __sanitizer_get_current_allocated_bytes() - bytes;
            auto key = u"Default"_ustr;
            auto mode = modes->getMember(key);
            assert(mode.is() && live() == count);
            auto name = mode->getMember(u"CommandArg"_ustr);
            assert(name.is() && static_cast<PropertyNode*>(name.get())->getValue(c) == Any(key));
            auto first = live();
            assert(deferred ? first > count : first == count);
            assert(mode->getMember(u"CommandArg"_ustr) == name && live() == first);
            std::printf("toolbar initial %zu properties %zu bytes, first use %zu properties\n",
                        count-start, retained, first-count);
            return apps;
        };
        layers(argv[2]);
        Components before(context(left.get()));
        auto a = open(before, false);
        layers(argv[3]);
        Components after(context(right.get()));
        auto b = open(after, true);
        compare(before, after, a, b);
        auto n = live();
        compare(before, after, a, b);
        assert(live() == n);
        OUString url = "file://" + OUString::fromUtf8(argv[3]);
        rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
            "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[4]));
        Components edited(context(right.get()));
        auto overrideValue = lookup(edited, "component org.openoffice.Office.UI.ToolbarMode "
                                    "Applications Calc Modes Default CommandArg");
        assert(static_cast<PropertyNode*>(overrideValue.get())->getValue(edited) == Any(u"Custom"_ustr));
        assert(left->requests.empty() && right->requests.empty());
        return 0;
    }
    if (argc == 5 && std::string_view(argv[1]) == "--cde-colors")
    {
        rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
        auto automatic = [](Components& c, unsigned expected) {
            auto set = lookup(c, "component org.openoffice.Office.UI ColorScheme ColorSchemes");
            auto bytes = __sanitizer_get_current_allocated_bytes();
            auto scheme = set->getMember(u"COLOR_SCHEME_LIBREOFFICE_AUTOMATIC"_ustr);
            auto retained = __sanitizer_get_current_allocated_bytes() - bytes;
            assert(scheme.is());
            unsigned count = 0;
            for (auto const& item : set->getMembers())
                ++count;
            assert(count == expected);
            assert(scheme == set->getMember(u"COLOR_SCHEME_LIBREOFFICE_AUTOMATIC"_ustr));
            std::printf("%u schemes, %zu retained bytes on first access\n", count, retained);
            return scheme;
        };
        layers(argv[2]);
        Components before(context(left.get()));
        auto prior = automatic(before, 3);
        layers(argv[3]);
        Components after(context(right.get()));
        auto current = automatic(after, 1);
        compare(before, after, prior, current);
        assert(groups == 94 && props == 102);
        OUString url = "file://" + OUString::fromUtf8(argv[3]);
        rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
            "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[4]));
        Components edited(context(right.get()));
        for (int pass = 0; pass != 2; ++pass)
        {
            auto node = lookup(edited, "component org.openoffice.Office.UI ColorScheme ColorSchemes "
                               "COLOR_SCHEME_LIBREOFFICE_AUTOMATIC DocColor Color");
            assert(node->kind() == Node::KIND_PROPERTY);
            assert(static_cast<PropertyNode*>(node.get())->getValue(edited) == Any(sal_Int32(1193046)));
        }
        assert(left->requests.empty() && right->requests.empty());
        std::puts("Automatic scheme and layered document color verified");
        return 0;
    }
    templateCopies251();
    if (argc >= 5 && std::string_view(argv[1]) == "--cost")
        return branchCosts251(argv);
    if (argc == 7 && std::string_view(argv[1]) == "--defaults")
        return checkBranches251(argv);
    if (argc == 3 && std::string_view(argv[1]) == "--invalid-scalars")
    {
        rtl::Reference<MissingProvider> isolated(new MissingProvider);
        layers(argv[2]);
        Components edited(context(isolated.get()));
        auto html = lookup(edited,"component org.openoffice.Office.Common Filter HTML Import");
        auto count = live();
        for (int retry = 0; retry != 2; ++retry)
        {
            try { html->getMembers(); assert(false); }
            catch (css::uno::RuntimeException const& ex)
            {
                assert(ex.Message == u"invalid scalar declarations");
            }
            assert(live() == count);
        }
        auto sibling = lookup(edited,"component org.openoffice.Office.Common Filter Microsoft Import");
        assert(sibling->getMember(u"MathTypeToMath"_ustr).is());
        return 0;
    }
    assert(argc == 6);
    mandatoryLayers251();
    rtl::Reference<MissingProvider> left(new MissingProvider), right(new MissingProvider);
    std::ifstream list(argv[3]);
    std::vector<std::string> paths;
    for (std::string path; std::getline(list, path);)
        paths.push_back(path);
    assert(!paths.empty());
    layers(argv[1]);
    Components prior(context(left.get()));
    size_t original = live();
    layers(argv[2]);
    Components trial(context(right.get()));
    size_t initial = live() - original;
    assert(initial < original && left->requests.empty() && right->requests.empty());
    std::printf("Unused properties %zu -> %zu\n", original, initial);
    if (std::getenv("SST251_CHECK_DEFAULTS"))
    {
        rtl::Reference<MissingProvider> isolated(new MissingProvider);
        Components edited(context(isolated.get()));
        auto group = lookup(edited,"component org.openoffice.Office.Common Drawinglayer");
        if (std::getenv("SST251_CHECK_SCALARS"))
        {
            auto html = lookup(edited,"component org.openoffice.Office.Common Filter HTML Import");
            auto other = lookup(edited,"component org.openoffice.Office.Common Filter Microsoft Import");
            auto a = html->getMembers().defaultField251(u"UnknownTag"_ustr);
            auto b = other->getMembers().defaultField251(u"SmartArtToShapes"_ustr);
            assert(a && a == b && a->frozen251());
            auto node = html->getMember(u"UnknownTag"_ustr);
            assert(node.get() != b);
            static_cast<PropertyNode*>(node.get())->setValue(INT_MAX,Any(true),true);
            assert(other->getMembers().defaultField251(u"SmartArtToShapes"_ustr) == b);
            auto copy = other->getMember(u"SmartArtToShapes"_ustr);
            assert(static_cast<PropertyNode*>(copy.get())->getValue(edited) == Any(false));
        }
        auto x = u"OverlayBuffer_Calc"_ustr;
        auto y = u"OverlayBuffer_Writer"_ustr;
        auto no = u"OverlayBuffer"_ustr;
        auto& members = group->getMembers();
        auto snapshot = members.defaultField251(y);
        assert(snapshot && snapshot->frozen251() && snapshot == members.defaultField251(x));
        assert(snapshot != members.defaultField251(no));
        auto clone = group->clone(true);
        auto value = group->getMember(x);
        assert(value.get() != snapshot && !value->frozen251());
        auto* prop = static_cast<PropertyNode*>(value.get());
        assert(prop->getValue(edited) == Any(true));
        prop->setValue(INT_MAX,Any(false),true);
        assert(prop->isModified() && prop->getValue(edited) == Any(false));
        assert(members.defaultField251(y) == snapshot);
        assert(clone->getMembers().defaultField251(x) == snapshot);
        for (auto sibling : {group->getMember(y),clone->getMember(x),clone->getMember(y)})
        {
            assert(sibling.get() != value.get() && !sibling->frozen251());
            auto* peer = static_cast<PropertyNode*>(sibling.get());
            assert(!peer->isModified() && peer->getValue(edited) == Any(true));
        }
        std::puts("Frozen defaults detached on write without changing siblings or clones");
    }
    const std::string key = "component org.openoffice.Office.Common Filter";
    auto old = lookup(prior,key);
    auto next = lookup(trial,key);
    auto baseline = live();
    old->getMembers();
    auto middle = live();
    next->getMembers();
    auto end = live();
    assert(end - middle < middle - baseline);
    std::printf("Filter immediate children added %zu -> %zu properties\n",
                middle - baseline, end - middle);
    assert(next->getMember(u"HTML"_ustr).is() && live() == end);
    for (int pass = 0; pass < 2; ++pass)
    {
        auto start = live();
        auto requests = right->requests.size();
        props = groups = leaves = 0;
        for (auto const& path : paths)
        {
            auto a = lookup(prior,path);
            auto b = lookup(trial,path);
            assert(b.is() && b->kind() == Node::KIND_GROUP);
            if (!pass && path.starts_with("templates "))
            {
                auto clone = b->clone(true);
                compare(prior, trial, a, clone);
                auto& map = clone->getMembers();
                assert(!map.empty());
                auto name = map.begin()->first;
                map.erase(name);
                assert(!clone->getMember(name).is() && b->getMember(name).is());
            }
            compare(prior, trial, a, b);
        }
        std::printf("Pass %d paths %zu groups %u props %u localized values %u new properties %zu\n",
                    pass, paths.size(), groups, props, leaves, live() - start);
        assert(!right->requests.empty() && left->requests == right->requests);
        assert(!pass || (live() == start && right->requests.size() == requests));
    }
    const std::string html = key + " HTML Import";
    auto flag = u"NumbersEnglishUS"_ustr;
    assert(static_cast<PropertyNode*>(lookup(trial, html)->getMember(flag).get())
               ->getValue(trial) == css::uno::Any(false));
    layers(argv[4]);
    Components damaged(context(right.get()));
    auto branch = lookup(damaged, html);
    auto count = live();
    for (unsigned retry = 0; retry != 2; ++retry)
    {
        try
        {
            branch->getMembers();
            assert(false);
        }
        catch (const css::uno::RuntimeException& e)
        {
            assert(e.Message == u"invalid schema span");
        }
        assert(live() == count);
    }
    assert(lookup(damaged, key + " Microsoft Import")->getMember(u"MathTypeToMath"_ustr).is());
    OUString url = "file://" + OUString::fromUtf8(argv[2]);
    rtl::Bootstrap::set(u"CONFIGURATION_LAYERS"_ustr,
        "xcsxcu:" + url + " res:" + url + " res:file://" + OUString::fromUtf8(argv[5]));
    Components changed(context(right.get()));
    for (int pass = 0; pass != 2; ++pass)
    {
        auto node = lookup(changed, html)->getMember(flag);
        assert(node.is() && node->kind() == Node::KIND_PROPERTY);
        assert(static_cast<PropertyNode*>(node.get())->getValue(changed) == css::uno::Any(true));
    }
    std::puts("Bad nested group rejected twice, sibling and layered override passed");
    return 0;
}
catch (const css::uno::Exception& error)
{
    std::fprintf(stderr, "%s\n", OUStringToOString(error.Message, RTL_TEXTENCODING_UTF8).getStr());
    return 1;
}
