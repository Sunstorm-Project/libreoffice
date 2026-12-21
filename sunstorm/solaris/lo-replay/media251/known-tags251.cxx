// SPDX-License-Identifier: MPL-2.0
// Host-side mirror of getKnowns in i18nlangtag/source/languagetag/languagetag.cxx.
#include "/src/i18nlangtag/source/languagetag/languagetag.cxx"
#include <i18nlangtag/mslangid.hxx>
#include <cstdio>
#include <set>

int main()
{
    std::set<OUString> names;
    const auto mappings = MsLangId::getDefinedLanguagetags();
    if (mappings.empty()) return 1;
    for (const auto& entry : mappings)
    {
        if (entry.mnLang == LANGUAGE_SYSTEM || entry.mnLang == LANGUAGE_DONTKNOW)
            return 2;
        for (const auto& text : LanguageTag(entry.mnLang).getFallbackStrings(true))
            names.insert(text);
    }
    if (names.empty()) return 3;
    for (const auto& text : names)
    {
        for (sal_Int32 i = 0; i < text.getLength(); ++i)
        {
            const auto c = text[i];
            if (c < 32 || c > 126) return 4;
            std::putchar(c);
        }
        std::putchar('\n');
    }
    // Record the map actually created by upstream enumeration, including
    // its first-wins behavior. Do not infer aliases from the XML registry.
    std::FILE* map = std::fopen("known-ids251.txt","w");
    if (!map) return 6;
    for (const auto& [text,impl] : theMapBcp47())
    {
        unsigned id = 0;
        for (const auto& [code,value] : theMapLangID())
            if (impl == value) {
                if (id) return 7;
                id = static_cast<unsigned short>(code);
            }
        if (!id) return 8;
        const auto word = OUStringToOString(text,RTL_TEXTENCODING_ASCII_US);
        if (word.getLength() != text.getLength()) return 9;
        std::fprintf(map,"%s %u\n",word.getStr(),id);
    }
    if (std::fclose(map)) return 10;
    std::FILE* ids = std::fopen("reserved-ids251.txt","w");
    if (!ids) return 11;
    for (const auto& item : theMapLangID())
        std::fprintf(ids,"%u\n",static_cast<unsigned>(static_cast<unsigned short>(item.first)));
    if (std::fclose(ids)) return 12;
    std::fprintf(stderr,"%zu ID entries, %zu canonical names\n",
                 theMapLangID().size(),theMapBcp47().size());
    std::fprintf(stderr, "%zu language mappings, %zu distinct fallback spellings\n",
                 mappings.size(), names.size());
    return std::fflush(stdout) ? 5 : 0;
}
