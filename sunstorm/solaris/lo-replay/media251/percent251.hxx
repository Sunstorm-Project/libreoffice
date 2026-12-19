// Whole, ungrouped zoom and status labels in known UI locales.
// Return -1 for the full CLDR path, 0 for no space or the separator.
#pragma once
#include <string_view>
namespace sstlang251 {
inline int percentSeparator(double value, std::u16string_view tag)
{
    if (!(value >= 1 && value < 1000) || value != static_cast<int>(value))
        return -1;
    using namespace std::literals;
    if (tag == u"en-US"sv || tag == u"en-GB"sv || tag == u"en-CA"sv ||
        tag == u"en-AU"sv || tag == u"it-IT"sv || tag == u"ja-JP"sv ||
        tag == u"zh-CN"sv || tag == u"zh-TW"sv || tag == u"ko-KR"sv ||
        tag == u"pt-BR"sv || tag == u"nl-NL"sv)
        return 0;
    if (tag == u"fr-FR"sv || tag == u"fr-CA"sv || tag == u"es-ES"sv ||
        tag == u"sl-SI"sv || tag == u"sv-SE"sv || tag == u"fi-FI"sv)
        return 0x00a0;
    if (tag == u"de-DE"sv || tag == u"de-AT"sv)
        return 0x202f;
    return -1;
}
}
