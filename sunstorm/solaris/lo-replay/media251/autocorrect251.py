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
struct Shortcut251 {
    using is_transparent = void;
    static const OUString& key(const OUString& s) { return s; }
    static const OUString& key(const SvxAutocorrWord& w) { return w.GetShort(); }
    size_t operator()(const SvxAutocorrWord& w) const noexcept
    {
        return (*this)(w.GetShort());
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
using AutocorrWordHashType = std::unordered_set<SvxAutocorrWord, Shortcut251, Shortcut251>;'''


def words(s):
    s = once(s, '#include <unordered_map>', '#include <unordered_set>')
    s = once(s, 'typedef std::unordered_map<OUString, SvxAutocorrWord> AutocorrWordHashType;', storage)
    s = once(s, ' : mHashIter->second;', ' : *mHashIter;')
    s = once(s, ' : &mHashIter->second;', ' : &*mHashIter;')
    s = once(s, '''        OUString aShort = aWord.GetShort();
        auto [it,inserted] = mpImpl->maHash.emplace( std::move(aShort), std::move(aWord) );
        if (inserted)
            return &(it->second);''', '''        auto [it,inserted] = mpImpl->maHash.emplace(std::move(aWord));
        if (inserted)
            return &*it;''')
    s = once(s, '''            SvxAutocorrWord pMatch = std::move(it->second);
            mpImpl->maHash.erase (it);
            return pMatch;''', '''            auto node = mpImpl->maHash.extract(it);
            return std::move(node.value());''')
    s = once(s, '''        for (auto & rPair : mpImpl->maHash)
            tmp.emplace_back(std::move(rPair.second));
        mpImpl->maHash.clear();''', '''        while (!mpImpl->maHash.empty())
        {
            auto node = mpImpl->maHash.extract(mpImpl->maHash.begin());
            tmp.emplace_back(std::move(node.value()));
        }''')
    s = once(s, '    // then do binary search on sorted vector',
             '''    if (mpImpl->maSortedVector.empty())
        return false;
    // then do binary search on sorted vector''')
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
    wrapper = signature + ''' const
{
    MatchText251 cache;
    return match251(*this, cache, pFnd, rTxt, rStt, nEndPos);
}

'''
    loops = s[end:]
    loops = once(loops, '    for (auto it = mpImpl->maHash.begin();',
                 '    MatchText251 cache;\n    for (auto it = mpImpl->maHash.begin();')
    if loops.count('WordMatches(&*it, rTxt, rStt, nEndPos)') != 2:
        raise ValueError('review primary search')
    loops = loops.replace('WordMatches(&*it, rTxt, rStt, nEndPos)',
                          'match251(*this, cache, &*it, rTxt, rStt, nEndPos)')
    return s[:begin] + scratch + helper + '\n{\n' + body + '}\n\n' + wrapper + loops


def adapt(s):
    return search(words(s))


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_text(adapt(path.read_text()))
