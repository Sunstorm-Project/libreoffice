// SPDX-License-Identifier: MPL-2.0
#include <com/sun/star/beans/XPropertySet.hpp>
#include <com/sun/star/beans/UnknownPropertyException.hpp>

static int checkControllers251(Components& components, bool broken)
{
    using css::beans::XPropertySet;
    const OUString keys[] = {u"Command"_ustr, u"Module"_ustr, u"Controller"_ustr, u"Value"_ustr};
    auto checkpoint = [](const char* label) {
        std::fprintf(stderr,"controllers %s properties %zu bytes %zu requests %u\n",
            label,properties(),__sanitizer_get_current_allocated_bytes(),requests);
    };
    checkpoint("unused");
    for (auto const& kind : {u"PopupMenu"_ustr, u"StatusBar"_ustr, u"ToolBar"_ustr}) {
        rtl::Reference<RootAccess> root(new RootAccess(components,
            u"/org.openoffice.Office.UI.Controller/Registered/"_ustr + kind,
            u"en-US"_ustr, true));
        if (broken && kind == u"PopupMenu") {
            for (int i=0; i<2; ++i) {
                try { root->getElementNames(); return 1; }
                catch (css::uno::RuntimeException const& e) {
                    assert(e.Message==u"invalid registry field index");
                }
            }
            continue;
        }
        auto rows = root->getElementNames();
        assert(rows.getLength()==(kind==u"PopupMenu" ? 49 : kind==u"StatusBar" ? 1 : 122));
        auto open = [&](OUString const& name) {
            Reference<css::container::XNameAccess> child;
            assert(root->getByName(name) >>= child);
            return Reference<XPropertySet>(child, UNO_QUERY_THROW);
        };
        for (int pass=0;pass<2;++pass) {
            for (auto const& row : rows) {
                auto entry = open(row);
                std::printf("%s\t%s",kind.toUtf8().getStr(),row.toUtf8().getStr());
                for (const auto& key : keys) {
                    OUString text;
                    assert(entry->getPropertyValue(key) >>= text);
                    std::printf("\t%s",text.toUtf8().getStr());
                }
                std::puts("");
            }
            checkpoint(pass ? "repeat" : "first");
        }
        auto entry=open(rows[0]);
        try { entry->getPropertyValue(u"Missing"_ustr); return 2; }
        catch(css::beans::UnknownPropertyException const&) {}
        auto old=entry->getPropertyValue(keys[2]);
        auto value=Any(u"com.example.TestController"_ustr);
        entry->setPropertyValue(keys[2],value);
        assert(root->hasPendingChanges());
        assert(open(rows[0])->getPropertyValue(keys[2])==value && value!=old);
        root->commitChanges();
        assert(!root->hasPendingChanges() && open(rows[0])->getPropertyValue(keys[2])==value);
        checkpoint("edited");
        // Enumeration must publish an ordinary editable configuration
        // with precisely the same strings, including omitted defaults.
        for (auto const& row : rows) {
            auto x = open(row);
            Any vals[4];
            for (int j=0;j<4;++j) vals[j]=x->getPropertyValue(keys[j]);
            Reference<css::container::XNameAccess> children(x,UNO_QUERY_THROW);
            assert(children->getElementNames().getLength()==4);
            for (int j=0;j<4;++j) assert(x->getPropertyValue(keys[j])==vals[j]);
        }
        checkpoint("expanded");
    }
    return std::fflush(stdout) || std::ferror(stdout);
}
