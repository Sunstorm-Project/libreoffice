// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <uielement/menubarmanager.hxx>

namespace framework
{
struct MenuPlan251
{
    using Rows = css::uno::Reference<css::container::XIndexAccess>;
    using Provider = css::uno::Reference<css::frame::XDispatchProvider>;
    std::vector<Rows> pending;

    bool reserve(sal_uInt16&, const Rows&, const OUString&, const OUString&,
                 css::uno::Reference<css::uno::XInterface>*);
    Rows take(sal_uInt16);
    static void open(Menu*, const OUString&, const Rows&, const Provider&);
    static void fill(sal_uInt16&, Menu*, const OUString&, const Rows&, const Provider&,
                     MenuPlan251*, bool);
    static void configure(sal_uInt16&, Menu*, const OUString&, const Rows&,
                          const css::uno::Reference<css::util::XURLTransformer>&,
                          MenuPlan251*);
};
}
