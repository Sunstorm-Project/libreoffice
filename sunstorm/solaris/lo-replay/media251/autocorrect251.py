# SPDX-License-Identifier: MPL-2.0
"""Keep one AutoCorrect key and reuse input slices within a single search."""

from pathlib import Path
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("review AutoCorrect source near " + old[:64])
    return text.replace(old, new)


storage = '''// The shortcut already belongs to the word. Keep the original OUString
// hash and equality, including for heterogeneous lookups and removals.
// Imported literal substitutions for single Unicode scalars need no
// separate string until a match, removal or enumeration exposes them.
// Keep the three bytes in the existing SPARC word's tail padding.
struct Imported251 : SvxAutocorrWord {
    unsigned char low = 0, mid = 0, high = 0;

    explicit Imported251(SvxAutocorrWord w) : SvxAutocorrWord(std::move(w)) {}
    Imported251(const OUString& key, unsigned value)
        : SvxAutocorrWord(key, OUString()), low(value), mid(value >> 8), high(value >> 16) {}

    void expand()
    {
        unsigned value = low | (unsigned(mid) << 8) | (unsigned(high) << 16);
        if (!value)
            return;
        sal_Unicode text[2];
        if (value > 0xffff)
        {
            text[0] = 0xd800 + ((value - 0x10000) >> 10);
            text[1] = 0xdc00 + (value & 1023);
        }
        else
            text[0] = value;
        *this = Imported251(SvxAutocorrWord(GetShort(), OUString(text, value > 0xffff ? 2 : 1)));
    }
};
static_assert(sizeof(Imported251) == sizeof(SvxAutocorrWord));

struct Entry251 {
    mutable Imported251 word;
    explicit Entry251(SvxAutocorrWord w) : word(std::move(w)) {}
    Entry251(const OUString& key, unsigned value) : word(key, value) {}
    const SvxAutocorrWord& get() const { word.expand(); return word; }
};

struct Shortcut251 {
    using is_transparent = void;
    static const OUString& key(const OUString& s) { return s; }
    static const OUString& key(const Entry251& w) { return w.word.GetShort(); }
    size_t operator()(const Entry251& w) const noexcept
    {
        return (*this)(w.word.GetShort());
    }
    size_t operator()(const OUString& s) const noexcept
    {
        return std::hash<OUString>{}(s);
    }
    template<typename A, typename B> bool operator()(const A& a, const B& b) const
    {
        return key(a) == key(b);
    }
};
using AutocorrWordHashType = std::unordered_set<Entry251, Shortcut251, Shortcut251>;'''


def words(s):
    s = once(s, '#include <unordered_map>', '#include <unordered_set>')
    s = once(s, 'typedef std::unordered_map<OUString, SvxAutocorrWord> AutocorrWordHashType;', storage)
    s = once(s, ' : mHashIter->second;', ' : mHashIter->get();')
    s = once(s, ' : &mHashIter->second;', ' : &mHashIter->get();')
    s = once(s, '''        OUString aShort = aWord.GetShort();
        auto [it,inserted] = mpImpl->maHash.emplace( std::move(aShort), std::move(aWord) );
        if (inserted)
            return &(it->second);''', '''        auto [it,inserted] = mpImpl->maHash.emplace(std::move(aWord));
        if (inserted)
            return &it->get();''')
    s = once(s, '''            SvxAutocorrWord pMatch = std::move(it->second);
            mpImpl->maHash.erase (it);
            return pMatch;''', '''            auto node = mpImpl->maHash.extract(it);
            node.value().word.expand();
            return std::move(node.value().word);''')
    s = once(s, '''        for (auto & rPair : mpImpl->maHash)
            tmp.emplace_back(std::move(rPair.second));
        mpImpl->maHash.clear();''', '''        while (!mpImpl->maHash.empty())
        {
            auto node = mpImpl->maHash.extract(mpImpl->maHash.begin());
            node.value().word.expand();
            tmp.emplace_back(std::move(node.value().word));
        }''')
    s = once(s, '    // then do binary search on sorted vector',
             '''    if (mpImpl->maSortedVector.empty())
        return false;
    // then do binary search on sorted vector''')
    s = once(s, '    (void)Insert(SvxAutocorrWord( sWrong, sRight, bOnlyTxt ));', '''
    if (bOnlyTxt && mpImpl->maSortedVector.empty() && !sWrong.startsWith(".*")
        && !sWrong.endsWith(".*"))
    {
        unsigned value = 0;
        if (sRight.getLength() == 1)
            value = sRight[0];
        else if (sRight.getLength() == 2 && sRight[0] >= 0xd800 && sRight[0] <= 0xdbff
                 && sRight[1] >= 0xdc00 && sRight[1] <= 0xdfff)
            value = 0x10000 + ((sRight[0] - 0xd800) << 10) + sRight[1] - 0xdc00;
        if (value)
        {
            mpImpl->maHash.emplace(sWrong, value);
            return;
        }
    }
    (void)Insert(SvxAutocorrWord( sWrong, sRight, bOnlyTxt ));''')
    return once(s, 'WordMatches(&it->second,', 'WordMatches(&*it,')


scratch = '''namespace {
// The same text range is tested against many shortcuts. A search can
// change its start and a colon can extend the range by one character.
// Most colon names have different lengths. Use a small direct-mapped
// cache on the stack, keyed by length and checked against both bounds.
struct MatchText251 {
    struct Range {
        sal_Int32 start = -1;
        OUString text;
    };
    Range ranges[16];

    const OUString& get(std::u16string_view input, sal_Int32 pos, sal_Int32 size)
    {
        auto& range = ranges[static_cast<unsigned>(size) % 16];
        if (range.start != pos || range.text.getLength() != size)
        {
            range.text = OUString(input.substr(pos, size));
            range.start = pos;
        }
        return range.text;
    }
};
'''


def search(s):
    begin = s.index('std::optional<SvxAutocorrWord>\nSvxAutocorrWordList::WordMatches(')
    end = s.index('std::optional<SvxAutocorrWordList::WordSearchStatus>\nSvxAutocorrWordList::SearchWordsInList(', begin)
    signature, body = s[begin:end].split(' const\n{\n', 1)
    helper = once(signature, 'SvxAutocorrWordList::WordMatches(',
                  'match251(const SvxAutocorrWordList& list, MatchText251& cache,\n         ')
    if body.count('if (ContainsPattern(aShort))') != 2:
        raise ValueError('review wildcard priority')
    body = body.replace('if (ContainsPattern(aShort))', 'if (list.ContainsPattern(aShort))')
    body = once(body, 'OUString sWord( rTxt.substr(nCalcStt, rChk.getLength() - left_wildcard) );',
                'const OUString& sWord = cache.get(rTxt, nCalcStt, rChk.getLength() - left_wildcard);')
    for test, expr in [('startsWith', 'starts_with'), ('endsWith', 'ends_with')]:
        body = once(body, 'rChk.'+test+'( ".*" )', 'std::u16string_view(rChk).'+expr+'(u".*")')
    helper = once(helper, 'const SvxAutocorrWord *pFnd,', 'const Entry251* entry, const SvxAutocorrWord *pFnd,')
    body = once(body, 'return *pFnd;', 'return entry ? entry->get() : *pFnd;')
    wrapper = signature + ''' const
{
    MatchText251 cache;
    return match251(*this, cache, nullptr, pFnd, rTxt, rStt, nEndPos);
}

'''
    loops = s[end:]
    loops = once(loops, '    for (auto it = mpImpl->maHash.begin();',
                 '    MatchText251 cache;\n    for (auto it = mpImpl->maHash.begin();')
    if loops.count('WordMatches(&*it, rTxt, rStt, nEndPos)') != 2:
        raise ValueError('review primary search')
    loops = loops.replace('WordMatches(&*it,', 'match251(*this, cache, &*it, &it->word,', 1)
    loops = once(loops, 'WordMatches(&*it,', 'match251(*this, cache, nullptr, &*it,')
    loops = once(loops, '''    while(rStatus.StepIter())
    {
        if(auto pTmp = WordMatches(rStatus.GetWordAtIter(),''', '''    MatchText251 cache;
    auto& iter = *rStatus.mAutocorrWordListIter.mpImpl;
    while(rStatus.StepIter())
    {
        const Entry251* entry = iter.mHashIter == iter.mHashEnd ? nullptr : &*iter.mHashIter;
        if(auto pTmp = match251(*this, cache, entry, entry ? &entry->word : rStatus.GetWordAtIter(),''')
    return s[:begin] + scratch + helper + '\n{\n' + body + '}\n\n' + wrapper + loops


def adapt(s):
    return search(words(s))


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_text(adapt(path.read_text()))
