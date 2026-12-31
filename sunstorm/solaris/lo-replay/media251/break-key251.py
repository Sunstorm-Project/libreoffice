# SPDX-License-Identifier: MPL-2.0
"""Reuse system-locale key bytes across text-boundary requests in all editors."""
from hashlib import sha256

stem = 'i18npool/source/breakiterator/breakiterator_unicode'
system = '_ZN8MsLangId15getRealLanguageEN4o3tl10strong_intIt15LanguageTypeTagEE'
resolve = """
    // Empty Language resolves to the current system language. Recheck that
    // identity for every request. Keep just the tag bytes on the same thread
    // as the ICU map. Rule selection and text installation still run below.
    if (rLocale.Language.isEmpty())
    {
        struct SystemKey251
        {
            sal_uInt16 language;
            sal_Int32 length;
            char bytes[64];
        };
        static thread_local SystemKey251 previous{};
        const auto language = static_cast<sal_uInt16>(MsLangId::getRealLanguage(LANGUAGE_SYSTEM));
        if (previous.length > 0 && previous.language == language)
        {
            std::memcpy(aKeyBuf.getMutableStr(), previous.bytes, previous.length);
            aKeyBuf.setLength(previous.length);
        }
        else
        {
            LanguageTag::convertToBcp47(aKeyBuf, rLocale);
            previous.length = aKeyBuf.getLength();
            previous.language = language;
            std::memcpy(previous.bytes, aKeyBuf.getMutableStr(), previous.length);
        }
    }
    else
        LanguageTag::convertToBcp47(aKeyBuf, rLocale);"""


same_text = """
            // The character iterator has one rule. Compare the installed
            // full key and current backing string before rebuilding it.
            if (rBreakType == LOAD_CHARACTER_BREAKITERATOR && breakType == 3
                && nWordType == 0 && rule && std::strcmp(rule, "char") == 0
                && icuBI->mpValue && icuBI->mpValue->mpBreakIterator
                && icuBI->mpValue->maICUText.pData == rText.pData)
            {
                static_assert(LOAD_CHARACTER_BREAKITERATOR == 0);
                const auto& key = icuBI->maBIMapKey;
                constexpr std::string_view suffix = ";char;3;0;0";
                if (key.getLength() == previous.length + static_cast<sal_Int32>(suffix.size())
                    && !std::memcmp(key.getStr(), previous.bytes, previous.length)
                    && !std::memcmp(key.getStr() + previous.length, suffix.data(), suffix.size()))
                    return;
            }
"""


def transform(text):
    if sha256(text.encode()).hexdigest() != '61dbfd022203f19027ede50659baf18e54e5357e516232b022f510451ad4cf71':
        raise ValueError('review Unicode break iterator and locale key semantics')
    old = '\n    LanguageTag::convertToBcp47(aKeyBuf, rLocale);'
    if text.count(old) != 1:
        raise ValueError('review break iterator key')
    marker = '            std::memcpy(aKeyBuf.getMutableStr(),'
    if resolve.count(marker)!=1:
        raise ValueError('review cached key copy')
    return text.replace('#include <breakiterator_unicode.hxx>',
                        '#include <breakiterator_unicode.hxx>\n#include <i18nlangtag/mslangid.hxx>\n#include <cstring>').replace(
                            old, resolve.replace(marker,same_text+marker))
