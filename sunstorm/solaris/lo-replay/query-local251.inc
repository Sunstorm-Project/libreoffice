// SPDX-License-Identifier: MPL-2.0
#include "query-bases251.hxx"
#include <cppuhelper/implbase_ex.hxx>
#include <memory>

namespace sst_query251 {
namespace {

struct Local {
    rtl::Reference<unoidl::Manager> registry;

    [[noreturn]] static void invalid(OUString const& name) {
        throw css::uno::RuntimeException("cannot get type description for type \"" + name + "\"!");
    }

    static bool root(OUString const& name) {
        return name == "com.sun.star.uno.XInterface";
    }

    std::vector<OUString> bases(OUString const& name) const {
        try {
            auto entity = registry->findEntity(name);
            if (!entity.is() || entity->getSort() != unoidl::Entity::SORT_INTERFACE_TYPE)
                invalid(name);
            auto const& parents = static_cast<unoidl::InterfaceTypeEntity*>(
                entity.get())->getDirectMandatoryBases();
            std::vector<OUString> names;
            names.reserve(parents.size());
            for (auto const& parent : parents)
                names.push_back(parent.name);
            return names;
        } catch (unoidl::FileFormatException const& e) {
            throw css::uno::DeploymentException(
                "unoidl::FileFormatException for <" + e.getUri() + ">: " + e.getDetail());
        }
    }
};

using Graph = Bases<OUString, sal_IntPtr, Local>;
using Access = css::container::XHierarchicalNameAccess;
struct Registration {
    Access* key;
    std::shared_ptr<Graph> graph;
};
struct State {
    std::mutex mutex;
    std::vector<Registration> managers;
};
State& state() {
    static State s;
    return s;
}

} // namespace

void install(css::container::XHierarchicalNameAccess* key) {
    auto* native = dynamic_cast<cppuhelper::TypeManager*>(key);
    std::shared_ptr<Graph> graph;
    if (native)
        graph = std::make_shared<Graph>(Local{rtl::Reference<unoidl::Manager>(
            native->queryRegistry251())});
    auto& s = state();
    std::scoped_lock guard(s.mutex);
    s.managers.push_back({key, std::move(graph)});
}

void revoke(css::container::XHierarchicalNameAccess* key) {
    std::shared_ptr<Graph> release;
    auto& s = state();
    std::scoped_lock guard(s.mutex);
    for (auto i = s.managers.begin(); i != s.managers.end(); ++i) {
        if (i->key == key) {
            release = std::move(i->graph);
            s.managers.erase(i);
            return;
        }
    }
}

Result lookup(cppu::type_entry const* entries, sal_Int32& cursor, sal_Int32 count,
              typelib_TypeDescriptionReference const* wanted, sal_IntPtr& offset)
{
    // Pre-registered type descriptions already own the authoritative base
    // list. Bootstrap, non-local and multi-manager callback chains retain
    // their normal provider selection. Never retry a failed local query.
    auto const* top = entries[cursor].m_type.typeRef;
    if (top->pType && top->pType->pWeakRef)
        return Result::Registered;
    std::shared_ptr<Graph> graph;
    {
        auto& s = state();
        std::scoped_lock guard(s.mutex);
        if (s.managers.size() != 1 || !s.managers.front().graph)
            return Result::Registered;
        graph = s.managers.front().graph;
    }
    return graph->lookupRun<Result>(
        cursor, count, OUString::unacquired(&wanted->pTypeName), offset,
        [entries](sal_Int32 i, sal_IntPtr& start) -> OUString const* {
            auto const* ref = entries[i].m_type.typeRef;
            if (ref->pType && ref->pType->pWeakRef)
                return nullptr;
            start = entries[i].m_offset;
            return &OUString::unacquired(&ref->pTypeName);
        });
}
} // namespace sst_query251
