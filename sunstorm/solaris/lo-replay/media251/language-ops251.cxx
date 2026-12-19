#define SST_LANGUAGE_PROVIDER
#include "language-ops251.hxx"
#include <unicode/numfmt.h>
#include <unicode/regex.h>
#include <memory>

namespace sstlang251 {
namespace {
bool matches(const icu::UnicodeString& pattern, const icu::UnicodeString& input,
             uint32_t flags, UErrorCode& status, bool prefix)
{
    icu::RegexMatcher matcher(pattern, input, flags, status);
    return prefix || matcher.matches(status);
}

bool percent(const icu::Locale& locale, double number, UErrorCode& status,
             icu::UnicodeString& output)
{
    std::unique_ptr<icu::NumberFormat> fmt(
        icu::NumberFormat::createPercentInstance(locale, status));
    if (U_FAILURE(status) || !fmt)
        return false;
    fmt->format(number / 100, output);
    return true;
}

Result formula(const OUString& aExpression, const OUString& aText,
               const OUString& aReplacement, sal_Int32 nOccurrence,
               bool bReplacement, bool bGlobalReplacement, OUString& result)
{
#include "formula251.inc"
}
}
extern "C" SAL_DLLPUBLIC_EXPORT const Operations* sst_language_v1()
{
    static const Operations api = {
        ucsdet_open, ucsdet_close, ucsdet_setText, ucsdet_detectAll,
        ucsdet_getName, ucsdet_getConfidence, matches, percent, formula
    };
    return &api;
}
}
