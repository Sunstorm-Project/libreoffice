#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Native GCC fixture. This exercises the linking technique, not the SPARC ABI.
set -euo pipefail
cxx=${CXX:-g++}
members=(class_type_info.o si_class_type_info.o vmi_class_type_info.o tinfo.o)
ar x "$("$cxx" -print-file-name=libsupc++.a)" "${members[@]}"
cat > boundary.cxx <<'CPP'
#include <cassert>
#include <typeinfo>
#include <cxxabi.h>

struct A { virtual ~A() = default; };
struct B : A {};
struct C { virtual ~C() = default; };
struct D : B, virtual C {};
struct E : C {};

using Fn = void (*)();
extern "C" {
A* create();
const std::type_info* identity(unsigned);
void inspect(C*);
void raise_d();
void receive(Fn);
}

static void check(A* a)
{
    assert(dynamic_cast<B*>(a));
    C* c = dynamic_cast<C*>(a);
    assert(c && dynamic_cast<A*>(c) == a && !dynamic_cast<E*>(a));
    assert(&typeid(*c) == &typeid(D));
    assert(&typeid(typeid(D)) == &typeid(__cxxabiv1::__vmi_class_type_info));
    assert(&typeid(typeid(B)) == &typeid(__cxxabiv1::__si_class_type_info));
    assert(&typeid(typeid(A)) == &typeid(__cxxabiv1::__class_type_info));
}

static const std::type_info* const types[] = {
    &typeid(A), &typeid(B), &typeid(C), &typeid(D), &typeid(E),
    &typeid(std::type_info), &typeid(__cxxabiv1::__class_type_info),
    &typeid(__cxxabiv1::__si_class_type_info), &typeid(__cxxabiv1::__vmi_class_type_info)
};

#ifdef SHARED
A* create() { return new D; }
const std::type_info* identity(unsigned i) { return types[i]; }
void inspect(C* c) { check(dynamic_cast<A*>(c)); }
void raise_d() { throw D(); }
void receive(Fn f)
{
    try { f(); }
    catch (A& a) { check(&a); return; }
    assert(false);
}
#else
int main()
{
    for (unsigned i=0; i<sizeof(types)/sizeof(*types); ++i)
        assert(identity(i) == types[i]);
    D d;
    inspect(&d);
    A* a = create();
    check(a);
    delete a;
    receive([] { throw D(); });
    try { raise_d(); }
    catch (C& c) { check(dynamic_cast<A*>(&c)); return 0; }
    return 1;
}
#endif
CPP
"$cxx" -std=c++17 -O2 -fPIC -shared -DSHARED boundary.cxx -o libboundary.so
"$cxx" -std=c++17 -O2 -fPIC -c boundary.cxx -o main.o
{
    echo '{ local:'
    nm -g --defined-only "${members[@]}" | awk '$2=="T" {print $3";"}'
    echo '};'
} > local.map
for mode in control trial; do
    flags=()
    if [[ $mode == trial ]]; then
        flags=("${members[@]}" -Wl,--version-script=local.map)
    fi
    "$cxx" -no-pie -Wl,-E main.o "${flags[@]}" -L. -lboundary -Wl,-rpath,'$ORIGIN' -o "$mode"
    if [[ $mode == trial ]]; then
        nm -D --defined-only trial > symbols
        for cls in N10__cxxabiv117__class_type_infoE N10__cxxabiv120__si_class_type_infoE \
                   N10__cxxabiv121__vmi_class_type_infoE St9type_info; do
            for kind in I S V; do grep -q " V _ZT$kind$cls$" symbols; done
        done
    fi
    "./$mode"
    LD_BIND_NOW=1 "./$mode"
    echo "$mode passed lazy and eager C++ boundary checks"
done
