// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <iostream>
#include <unordered_set>
#include <typelib/typedescription.h>
#include <cppu/unotype.hxx>
#include "interfaces.hxx"

namespace {
std::unordered_set<rtl_uString*> seen;
size_t fixed = 0, bytes = 0;

void name(rtl_uString* s) {
    assert(s && s->length >= 0 && !s->buffer[s->length]);
    if (seen.insert(s).second && (s->refCount & 0x40000000)) {
        ++fixed;
        bytes += 10 + 2 * s->length;
    }
    std::cout << ' ';
    for (sal_Int32 i = 0; i < s->length; ++i) {
        assert(s->buffer[i] && s->buffer[i] <= 127);
        std::cout << char(s->buffer[i]);
    }
}
void ref(typelib_TypeDescriptionReference* value) {
    std::cout << ' ' << int(value->eTypeClass);
    name(value->pTypeName);
}
void list(sal_Int32 n, typelib_TypeDescriptionReference** items) {
    std::cout << ' ' << n;
    for (sal_Int32 k=0; k<n; ++k) ref(items[k]);
}
void show(css::uno::Type const& type) {
    typelib_TypeDescription* td = nullptr;
    typelib_typedescriptionreference_getDescription(&td, type.getTypeLibType());
    assert(td);
    if (td->eTypeClass != typelib_TypeClass_INTERFACE) {
        std::cout << "value " << int(td->eTypeClass) << ' ' << td->nSize << ' ' << td->nAlignment;
        name(td->pTypeName);
        if (td->eTypeClass == typelib_TypeClass_ENUM) {
            auto* e = reinterpret_cast<typelib_EnumTypeDescription*>(td);
            std::cout << ' ' << e->nDefaultEnumValue;
            for (int i=0; i<e->nEnumValues; ++i) {
                name(e->ppEnumNames[i]);
                std::cout << ' ' << e->pEnumValues[i];
            }
        } else {
            assert(td->eTypeClass == typelib_TypeClass_STRUCT || td->eTypeClass == typelib_TypeClass_EXCEPTION);
            auto* c = reinterpret_cast<typelib_CompoundTypeDescription*>(td);
            if (c->pBaseTypeDescription) name(c->pBaseTypeDescription->aBase.pTypeName);
            for (int i=0; i<c->nMembers; ++i) {
                name(c->ppMemberNames[i]);
                ref(c->ppTypeRefs[i]);
                std::cout << ' ' << c->pMemberOffsets[i];
            }
        }
        std::cout << '\n';
        typelib_typedescription_release(td);
        return;
    }
    auto* it = reinterpret_cast<typelib_InterfaceTypeDescription*>(td);
    std::cout << "interface";
    name(td->pTypeName);
    for (sal_Int32 i=0; i<it->nBaseTypes; ++i) name(it->ppBaseTypes[i]->aBase.pTypeName);
    list(it->nAllMembers, it->ppAllMembers);
    std::cout << '\n';
    for (sal_Int32 j=0; j<it->nMembers; ++j) {
        typelib_TypeDescription* child = nullptr;
        typelib_typedescriptionreference_getDescription(&child, it->ppMembers[j]);
        assert(child);
        auto* member = reinterpret_cast<typelib_InterfaceMemberTypeDescription*>(child);
        std::cout << "member " << member->nPosition;
        name(child->pTypeName);
        name(member->pMemberName);
        if (child->eTypeClass == typelib_TypeClass_INTERFACE_METHOD) {
            auto* m = reinterpret_cast<typelib_InterfaceMethodTypeDescription*>(child);
            std::cout << " method " << int(m->bOneWay);
            ref(m->pReturnTypeRef);
            for (sal_Int32 i=0; i<m->nParams; ++i) {
                auto const& p = m->pParams[i];
                name(p.pName);
                ref(p.pTypeRef);
                std::cout << ' ' << int(p.bIn) << ' ' << int(p.bOut);
            }
            list(m->nExceptions, m->ppExceptions);
        } else {
            assert(child->eTypeClass == typelib_TypeClass_INTERFACE_ATTRIBUTE);
            auto* a = reinterpret_cast<typelib_InterfaceAttributeTypeDescription*>(child);
            std::cout << " attribute " << int(a->bReadOnly);
            ref(a->pAttributeTypeRef);
            list(a->nGetExceptions, a->ppGetExceptions);
            list(a->nSetExceptions, a->ppSetExceptions);
        }
        std::cout << '\n';
        typelib_typedescription_release(child);
    }
    typelib_typedescription_release(td);
}
}
int main() {
    for (int i = 0; i != 2; ++i) {
#include "visit.inc"
        std::cerr << fixed << " static strings, " << bytes << " bytes\n";
    }
}
