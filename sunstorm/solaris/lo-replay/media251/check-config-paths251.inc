// SPDX-License-Identifier: MPL-2.0
#include <com/sun/star/container/NoSuchElementException.hpp>
#include <com/sun/star/lang/IllegalArgumentException.hpp>

// Exercise the actual provider, including pending changes. Run this after
// the flat access checks so the control can detach its frozen defaults.
static void checkPaths251(RootAccess& drawing, OUString const& x, OUString const& y)
{
    auto& fields = static_cast<Access&>(drawing).getNode()->getMembers();
    auto frozen = fields.defaultField251(y);
    assert(frozen && frozen == fields.defaultField251(x));
    auto before = properties();
    auto calls = requests;
    assert(drawing.hasByHierarchicalName(x) && drawing.hasPropertyByHierarchicalName(y));
    assert(drawing.getByHierarchicalName(x) == Any(true));
    assert(drawing.getHierarchicalPropertyValue(y) == Any(true));
    unsigned first = requests - calls;
    calls = requests;
    for (int i=0; i<100; ++i) {
        assert(drawing.hasByHierarchicalName(x) && drawing.hasPropertyByHierarchicalName(y));
        assert(drawing.getByHierarchicalName(x) == Any(true));
        assert(drawing.getHierarchicalPropertyValue(y) == Any(true));
    }
    unsigned repeat = requests - calls;
    std::fprintf(stderr, "path requests first %u repeat100 %u detached %zu\n",
                 first, repeat, properties()-before);
    if (std::getenv("SST251_CHECK_PATHS"))
        assert(first == 0 && repeat == 0 && properties() == before
               && frozen == fields.defaultField251(x)
               && frozen == fields.defaultField251(y));
    assert(drawing.getByHierarchicalName(
        u"/org.openoffice.Office.Common/Drawinglayer/OverlayBuffer_Writer"_ustr) == Any(true));
    Sequence<OUString> pair{x,y};
    auto values = drawing.getHierarchicalPropertyValues(pair);
    assert(values.getLength()==2 && values[0]==Any(true) && values[1]==Any(true));
    for (auto const& missing : {OUString(x + u"/"), OUString(x + u"/bad"), u"Unknown251"_ustr}) {
        assert(!drawing.hasByHierarchicalName(missing));
        assert(!drawing.hasPropertyByHierarchicalName(missing));
        try { drawing.getByHierarchicalName(missing); assert(false); }
        catch (css::container::NoSuchElementException const&) {}
        try { drawing.getHierarchicalPropertyValue(missing); assert(false); }
        catch (css::beans::UnknownPropertyException const&) {}
        try { drawing.getHierarchicalPropertyValues({x,missing}); assert(false); }
        catch (css::lang::IllegalArgumentException const&) {}
    }
    assert(drawing.getPropertyByHierarchicalName(x).Name==x);
    drawing.setHierarchicalPropertyValue(x, Any(false));
    assert(drawing.hasPendingChanges() && drawing.getByHierarchicalName(x)==Any(false));
    assert(drawing.getByHierarchicalName(y)==Any(true));
    drawing.setHierarchicalPropertyValue(x, Any(true));
    drawing.commitChanges();
    assert(!drawing.hasPendingChanges() && drawing.getByHierarchicalName(x)==Any(true));
}
