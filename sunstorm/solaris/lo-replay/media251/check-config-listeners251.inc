// SPDX-License-Identifier: MPL-2.0
#include "childaccess.hxx"
#include <com/sun/star/util/ElementChange.hpp>
#include <com/sun/star/beans/UnknownPropertyException.hpp>
#include <com/sun/star/beans/XPropertyChangeListener.hpp>
#include <com/sun/star/beans/XPropertiesChangeListener.hpp>
#include <com/sun/star/beans/XVetoableChangeListener.hpp>
#include <com/sun/star/container/XContainerListener.hpp>
#include <com/sun/star/util/XChangesListener.hpp>

namespace {
struct Observer251 final : cppu::WeakImplHelper<css::beans::XPropertyChangeListener,
                                                css::beans::XPropertiesChangeListener,
                                                css::beans::XVetoableChangeListener,
                                                css::container::XContainerListener,
                                                css::util::XChangesListener> {
    unsigned disposed=0, single=0, multi=0, replaced=0, changed=0;
    css::beans::XPropertySet* unsubscribe = nullptr;
    void SAL_CALL disposing(css::lang::EventObject const& e) override {
        assert(e.Source.is());
        ++disposed;
    }
    void SAL_CALL propertyChange(css::beans::PropertyChangeEvent const& e) override {
        assert(e.PropertyName == u"OverlayBuffer_Calc");
        ++single;
        if (unsubscribe)
            unsubscribe->removePropertyChangeListener(e.PropertyName, this);
    }
    void SAL_CALL propertiesChange(Sequence<css::beans::PropertyChangeEvent> const& events) override {
        assert(events.getLength() == 1 && events[0].PropertyName == u"OverlayBuffer_Calc");
        ++multi;
    }
    void SAL_CALL vetoableChange(css::beans::PropertyChangeEvent const&) override {}
    void SAL_CALL elementReplaced(css::container::ContainerEvent const&) override { ++replaced; }
    void SAL_CALL elementRemoved(css::container::ContainerEvent const&) override { assert(false); }
    void SAL_CALL elementInserted(css::container::ContainerEvent const&) override { assert(false); }
    void SAL_CALL changesOccurred(css::util::ChangesEvent const& e) override {
        assert(e.Changes.getLength() == 1);
        ++changed;
    }
};
}

static void checkObservers251(Components& components) {
    // This standalone provider runs without an office type manager.
    (void)cppu::UnoType<css::util::ElementChange>::get();
    auto create = [&] {
        return rtl::Reference<RootAccess>(new RootAccess(components,
            u"/org.openoffice.Office.Common/Drawinglayer"_ustr, u"en-US"_ustr, true));
    };
    auto x = u"OverlayBuffer_Calc"_ustr;
    rtl::Reference<Observer251> probe(new Observer251);
    Reference<css::beans::XPropertyChangeListener> one(probe.get());
    Reference<css::beans::XPropertiesChangeListener> multi(probe.get());
    Reference<css::beans::XVetoableChangeListener> veto(probe.get());
    Reference<css::container::XContainerListener> container(probe.get());
    Reference<css::lang::XEventListener> event(one.get());
    auto heap = [] { return __sanitizer_get_current_allocated_bytes(); };
    auto access = create();
    auto& r = *access;
    assert(r.getPropertyValue(x) == Any(true));
    r.removePropertyChangeListener(x,one);
    r.removeVetoableChangeListener(x,veto);
    r.removeEventListener(event);
    r.removePropertiesChangeListener(multi);
    r.removeContainerListener(container);
    try {
        r.removePropertyChangeListener(u"absent251"_ustr,one);
        assert(false);
    } catch (css::beans::UnknownPropertyException const&) {}
    try {
        r.addEventListener({});
        assert(false);
    } catch (css::uno::RuntimeException const&) {}

    // Warm up the measurement itself, then measure a batch of listeners on
    // independent roots. These accesses have no pending modifications.
    auto warm = create();
    warm->addEventListener(event);
    warm->removeEventListener(event);
    rtl::Reference<RootAccess> roots[100];
    auto before = heap();
    for (auto& item : roots) item = create();
    auto opened = heap();
    for (auto& item : roots) item->removeEventListener(event);
    auto dormant = heap();
    auto start = std::clock();
    for (auto& item : roots) item->addEventListener(event);
    auto registered = heap();
    auto first = std::clock();
    for (auto& item : roots) item->removeEventListener(event);
    auto removed = heap();
    auto again = std::clock();
    for (auto& item : roots) item->addEventListener(event);
    auto repeat = std::clock();
    for (auto& item : roots) item->removeEventListener(event);
    assert(heap() == removed);
    std::fprintf(stderr, "observers251 root=%zu child=%zu dormant=%zu first=%zu removed=%zu ticks=%ld,%ld\n",
                 sizeof(RootAccess), sizeof(ChildAccess), opened-before, registered-dormant,
                 removed-dormant, long(first-start), long(repeat-again));
    if (std::getenv("SST251_RELEASE_OBSERVERS"))
        assert(removed == dormant);

    r.addEventListener(event);
    r.addContainerListener(container);
    r.addVetoableChangeListener(x,veto);
    r.addPropertiesChangeListener({x},multi);
    r.addPropertyChangeListener(x,one);
    r.addPropertyChangeListener(OUString(),one);
    probe->unsubscribe = &r;
    r.setPropertyValue(x,Any(false));
    assert(probe->single == 2 && probe->multi == 1 && probe->replaced == 1);
    r.setPropertyValue(x,Any(true));
    assert(probe->single == 3 && probe->multi == 2 && probe->replaced == 2);
    probe->unsubscribe = nullptr;
    r.removeEventListener(event);
    r.removeContainerListener(container);
    r.removeVetoableChangeListener(x,veto);
    r.removePropertiesChangeListener(multi);
    r.removePropertyChangeListener(OUString(),one);
    r.setPropertyValue(x,Any(false));
    assert(probe->single == 3 && probe->multi == 2 && probe->replaced == 2);
    assert(r.hasPendingChanges());
    r.commitChanges();
    assert(!r.hasPendingChanges());
    r.addVetoableChangeListener(x,veto);
    r.addEventListener(event);
    r.dispose();
    assert(probe->disposed == 2);
    r.dispose();
    r.addEventListener(event);
    assert(probe->disposed == 3);

    // A parent without any of the five local collections must still visit
    // its child, report aggregate changes and dispose a modified child.
    rtl::Reference<RootAccess> parent(new RootAccess(components,
        u"/org.openoffice.Office.Common"_ustr, u"en-US"_ustr, true));
    parent->addChangesListener(probe.get());
    Reference<css::beans::XPropertySet> child(parent->getByName(u"Drawinglayer"_ustr), UNO_QUERY_THROW);
    child->addPropertyChangeListener(x,one);
    child->setPropertyValue(x, Any(true));
    assert(probe->changed == 1 && probe->single == 4);
    parent->dispose();
    assert(probe->disposed == 5);
    // Disposal removes observers but must not silently discard pending edits.
    assert(parent->hasPendingChanges());
    parent->commitChanges();
    assert(!parent->hasPendingChanges() && create()->getPropertyValue(x) == Any(true));
    assert(probe->changed == 1 && probe->single == 4);
    std::fprintf(stderr, "listener callbacks %u %u %u %u %u\n", probe->single, probe->multi,
                 probe->replaced, probe->changed, probe->disposed);
}
