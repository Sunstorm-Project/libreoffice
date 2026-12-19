// Private ABI within a single Solaris replay. Keep the provider loaded for
// the lifetime of all detector handles and objects returned to clients.
#pragma once
#include <rtl/ustring.hxx>
#include <unicode/locid.h>
#include <unicode/ucsdet.h>
#include <unicode/unistr.h>

namespace sstlang251 {
enum class Result { Text, Invalid, Unavailable };
struct Operations {
    decltype(&ucsdet_open) open;
    decltype(&ucsdet_close) close;
    decltype(&ucsdet_setText) setText;
    decltype(&ucsdet_detectAll) detectAll;
    decltype(&ucsdet_getName) getName;
    decltype(&ucsdet_getConfidence) getConfidence;
    bool (*matches)(const icu::UnicodeString&, const icu::UnicodeString&,
                    uint32_t, UErrorCode&, bool);
    bool (*percent)(const icu::Locale&, double, UErrorCode&, icu::UnicodeString&);
    Result (*formula)(const OUString&, const OUString&, const OUString&,
                      sal_Int32, bool, bool, OUString&);
};
}

#ifndef SST_LANGUAGE_PROVIDER
#include <osl/module.hxx>
#include <com/sun/star/uno/RuntimeException.hpp>
namespace sstlang251 {
inline void anchor() {}
inline const Operations& get()
{
    static const Operations* const ops = [] {
        osl::Module m;
        if (!m.loadRelative(anchor, "libsstlanguage.so", SAL_LOADMODULE_NOW))
            throw css::uno::RuntimeException(u"Cannot load libsstlanguage.so"_ustr);
        auto factory = reinterpret_cast<const Operations* (*)()>(
            m.getFunctionSymbol("sst_language_v1"));
        const Operations* p = factory ? factory() : nullptr;
        if (!p || !p->open || !p->close || !p->setText || !p->detectAll ||
            !p->getName || !p->getConfidence || !p->matches || !p->percent || !p->formula)
            throw css::uno::RuntimeException(u"Incomplete language provider"_ustr);
        m.release();
        return p;
    }();
    return *ops;
}
}
#endif
