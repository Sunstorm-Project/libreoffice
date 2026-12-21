// Private SPARC link boundary. All operations remain in the original backend.
#include <biginteger.hxx>
#include <xmlsec/xmlsec_init.hxx>
#include <xmlsec/xmldocumentwrapper_xmlsecimpl.hxx>
#include <com/sun/star/uno/RuntimeException.hpp>
#include <osl/module.hxx>

struct XmlOperations251 {
    decltype(&initXmlSec) init;
    decltype(&deInitXmlSec) shutdown;
    decltype(&xmlsecurity::EqualDistinguishedNames) equal;
    decltype(&xmlsecurity::bigIntegerToNumericString) format;
    decltype(&xmlsecurity::numericStringToBigInteger) parse;
    XMLDocumentWrapper_XmlSecImpl* (*create)();
};

#ifdef SST_XML_PROVIDER
extern "C" SAL_DLLPUBLIC_EXPORT XmlOperations251 const* sst_xml_operations_v1()
{
    static constexpr XmlOperations251 api{
        initXmlSec, deInitXmlSec, xmlsecurity::EqualDistinguishedNames,
        xmlsecurity::bigIntegerToNumericString, xmlsecurity::numericStringToBigInteger,
        [] { return new XMLDocumentWrapper_XmlSecImpl(); }
    };
    return &api;
}
#else
namespace {
void anchor251() {}

XmlOperations251 const* resolve251()
{
    osl::Module module;
    if (!module.loadRelative(&anchor251, u"libsstxmlops.so"_ustr,
                             SAL_LOADMODULE_NOW | SAL_LOADMODULE_GLOBAL))
        throw css::uno::RuntimeException(u"Cannot load libsstxmlops.so for XML security"_ustr);
    using Entry = XmlOperations251 const* (*)();
    auto get = reinterpret_cast<Entry>(module.getFunctionSymbol("sst_xml_operations_v1"));
    auto api = get ? get() : nullptr;
    if (!api || !api->init || !api->shutdown || !api->equal || !api->format
        || !api->parse || !api->create)
        throw css::uno::RuntimeException(u"Incomplete XML security provider"_ustr);
    // Wrapper objects and the libxmlsec shutdown call can outlive the first request.
    module.release();
    return api;
}

XmlOperations251 const& operations251()
{
    static auto const api = resolve251();
    return *api;
}
}

void initXmlSec() { operations251().init(); }
void deInitXmlSec() { operations251().shutdown(); }
XMLDocumentWrapper_XmlSecImpl* createXmlWrapper251() { return operations251().create(); }

namespace xmlsecurity {
bool EqualDistinguishedNames(std::u16string_view a, std::u16string_view b, EqualMode mode)
{
    return operations251().equal(a, b, mode);
}

OUString bigIntegerToNumericString(const css::uno::Sequence<sal_Int8>& serial)
{
    return operations251().format(serial);
}

css::uno::Sequence<sal_Int8> numericStringToBigInteger(std::u16string_view serial)
{
    return operations251().parse(serial);
}
}
#endif
