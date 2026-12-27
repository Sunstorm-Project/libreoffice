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

    // Scalars in planes zero and one need just one high bit. Store
    // literal shortcut length and colon form beside it. The remaining
    // planes and patterns keep their original high byte (at most 16).
    static constexpr unsigned tagged = 0x80, colon = 0x40;
    void indexLiteral()
    {
        std::u16string_view key{GetShort()};
        if (high <= 1 && !key.empty() && key.size() <= 31
            && !key.starts_with(u".*") && !key.ends_with(u".*"))
        {
            high |= tagged | (key.size() << 1);
            if (key.front() == ':' && key.back() == ':')
                high |= colon;
        }
    }
    explicit Imported251(SvxAutocorrWord w) : SvxAutocorrWord(std::move(w)) { indexLiteral(); }
    Imported251(const OUString& key, unsigned value)
        : SvxAutocorrWord(key, OUString()), low(value), mid(value >> 8), high(value >> 16)
    { indexLiteral(); }

    bool possible(std::u16string_view text, sal_Int32 start, sal_Int32 end) const
    {
        assert(end >= 0);
        if (!(high & tagged))
            return true;
        const sal_Int32 length = (high >> 1) & 31;
        if ((high & colon) && static_cast<sal_Int32>(text.size()) > end && text[end] == ':')
            return length - 1 <= end;
        // The search may have moved start during a previous match.
        // Only the full matcher handles delimiters and transliteration.
        return end == length || (end > length && end - length <= start);
    }

    void expand()
    {
        const unsigned plane = high & tagged ? high & 1 : high;
        unsigned value = low | (unsigned(mid) << 8) | (plane << 16);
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
// One arena per noncopyable list. The hash table owns all individual
// lifetimes, including extracted nodes. Rehashing never moves a word.
// Bucket arrays keep their ordinary allocator and are released separately.
class WordPages251 {
    struct Link { Link* next; };
    struct Page {
        Page* previous;
        alignas(void*) unsigned char bytes[2016];
    };
    Page* head = nullptr;
    Link* free = nullptr;
    size_t used = sizeof(Page::bytes);
    size_t live = 0;
    // libstdc++ stores the next pointer and the word. libc++ also
    // stores the hash. A new node layout needs a build-time review.
#ifdef _LIBCPP_VERSION
    static constexpr size_t stride = sizeof(Entry251) + 2 * sizeof(void*);
#else
    static constexpr size_t stride = sizeof(Entry251) + sizeof(void*);
#endif
#ifdef __sparc__
    static_assert(stride == 16);
#endif

public:
    WordPages251() = default;
    WordPages251(const WordPages251&) = delete;
    WordPages251& operator=(const WordPages251&) = delete;
    ~WordPages251() { assert(!live && !head); }

    template<class T> T* take()
    {
        static_assert(alignof(T) <= alignof(Page) && sizeof(T) == stride
                      && stride <= sizeof(Page::bytes) && stride % alignof(Link) == 0);
        if (free)
        {
            auto p = free;
            free = p->next;
            ++live;
            return reinterpret_cast<T*>(p);
        }
        if (used + sizeof(T) > sizeof(Page::bytes))
        {
            auto page = new Page;
            page->previous = head;
            head = page;
            used = 0;
        }
        auto result = head->bytes + used;
        used += sizeof(T);
        ++live;
        return reinterpret_cast<T*>(result);
    }

    void put(void* p) noexcept
    {
        assert(live);
        if (--live)
            free = ::new(p) Link{free};
        else
        {
            while (head)
            {
                auto page = head;
                head = head->previous;
                delete page;
            }
            used = sizeof(Page::bytes);
            free = nullptr;
        }
    }
};

template<class T> struct WordAlloc251 {
    using value_type = T;
    WordPages251* pages;
    explicit WordAlloc251(WordPages251& owner) noexcept : pages(&owner) {}
    template<class U> WordAlloc251(const WordAlloc251<U>& other) noexcept : pages(other.pages) {}
    template<class U> bool operator==(const WordAlloc251<U>& other) const noexcept
    { return pages == other.pages; }
    T* allocate(size_t n)
    {
        if constexpr (!std::is_pointer_v<T> && !std::is_same_v<T, Entry251>)
        {
            if (n == 1) return pages->take<T>();
        }
        return std::allocator<T>().allocate(n);
    }
    void deallocate(T* p, size_t n) noexcept
    {
        if constexpr (!std::is_pointer_v<T> && !std::is_same_v<T, Entry251>)
        {
            if (n == 1) return pages->put(p);
        }
        std::allocator<T>().deallocate(p,n);
    }
};
using AutocorrWordHashType = std::unordered_set<Entry251, Shortcut251, Shortcut251,
                                                WordAlloc251<Entry251>>;'''


def words(s):
    s = once(s, '#include <unordered_map>', '#include <unordered_set>\n#include <type_traits>')
    s = once(s, 'typedef std::unordered_map<OUString, SvxAutocorrWord> AutocorrWordHashType;', storage)
    s = once(s, '    mutable AutocorrWordHashType maHash; // key is \'Short\'', '''    mutable WordPages251 pages;
    mutable AutocorrWordHashType maHash{WordAlloc251<Entry251>(pages)};

    void releaseHash251() const
    {
        AutocorrWordHashType empty(maHash.get_allocator());
        maHash.swap(empty);
    }''')
    s = once(s, '        maHash.clear();', '        releaseHash251();')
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
        }
        mpImpl->releaseHash251();''')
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
    # Apply this only while the upstream literal length and start tests match.
    if ('!nCalcStt || nCalcStt == rStt || left_wildcard || bColonNameColon ||' not in body
            or 'nCalcStt < rStt &&' not in body
            or "rTxt[nEndPos] == ':' && rChk[0] == ':' && rChk.endsWith(\":\")" not in body):
        raise ValueError('review literal shortcut boundaries')
    key = '    const OUString& rChk = pFnd->GetShort();'
    body = once(body, key, '''    if (entry && !entry->word.possible(rTxt, rStt, nEndPos))
        return std::nullopt;
''' + key)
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
