// SPDX-License-Identifier: MPL-2.0
// A miss needs no editable words. Probe only literal lengths admitted by
// the upstream delimiter rules, plus the wildcard group. A hit, or even
// an unsuccessful wildcard which moves the start, needs the original
// hash iteration order. Do not expose the probe's word or its position.
static bool stockCandidate251(const SvxAutocorrWordList& list, MatchText251& cache,
                              std::u16string_view text, sal_Int32 start, sal_Int32 end)
{
    using namespace StockCorrections251;
    assert(end >= 0);
    const bool colon = end < static_cast<sal_Int32>(text.size()) && text[end] == ':';
    for (unsigned length = 0; length < 32; ++length)
    {
        // Group zero contains all wildcard forms. For a colon name the
        // closing colon counts towards the length only at the cursor.
        const auto pos = end - static_cast<sal_Int32>(length);
        const bool plain = pos == 0 || (pos > 0 && (pos == start
            || (pos < start && IsWordDelim(text[pos-1]))));
        if (length && !plain && !(colon && pos >= -1))
            continue;
        for (unsigned k = boundaries[length]; k != boundaries[length+1]; ++k)
        {
            const auto tag = candidates[k];
            if (length && !plain && !(tag & 0x8000))
                continue;
            const unsigned i = (tag & 0x7fff) * 2;
            SvxAutocorrWord value(word(DocumentListIds[i]),word(DocumentListIds[i+1]),true);
            auto probe = start;
            if (match251(list,cache,nullptr,&value,text,probe,end) || probe != start)
                return true;
        }
    }
    return false;
}
