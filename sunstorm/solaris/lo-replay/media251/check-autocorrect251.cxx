// SPDX-License-Identifier: MPL-2.0
// The word, iterator, list and matching code come from EditEngine.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using sal_Int32 = std::int32_t;
using sal_Unicode = char16_t;
constexpr char16_t cNonBreakingSpace = 0xa0;
static size_t slices, comparisons, collators, expanded, expandedBytes;
#define EDITENG_DLLPUBLIC

struct OUString : std::u16string {
    using std::u16string::u16string;
    OUString(std::u16string s) : std::u16string(std::move(s)) {}
    explicit OUString(std::u16string_view v) : std::u16string(v) { ++slices; }
    int getLength() const { return int(size()); }
    int indexOf(char16_t ch) const { return int(find(ch)); }
    bool startsWith(const char* s) const { return starts_with(OUString(s,s+std::char_traits<char>::length(s))); }
    bool endsWith(const char* s) const { return ends_with(OUString(s,s+std::char_traits<char>::length(s))); }
    OUString copy(size_t i, size_t n=npos) const { return substr(i,n); }
    OUString subView(size_t i) const { return substr(i); }
};
static OUString operator+(std::u16string_view a, const OUString& b) {
    return OUString(a).append(b);
}
static OUString operator+(const OUString& a, std::u16string_view b) {
    return OUString(a).append(b);
}
struct OUStringBuffer : std::u16string {
    OUString makeStringAndClear() { return std::move(*this); }
};
template<> struct std::hash<OUString> {
    size_t operator()(const OUString& s) const {
        uint32_t h=s.size();
        for (auto c:s) h=h*31+c;
        return h;
    }
};
struct TransliterationWrapper {
    static char16_t fold(char16_t c) {
        if (c>=0xff01 && c<=0xff5e) return c-0xfee0;
        if (c>=0x30a1 && c<=0x30f6) return c-0x60;
        return c;
    }
    bool isEqual(const OUString& a,const OUString& b) {
        ++comparisons;
        return std::equal(a.begin(),a.end(),b.begin(),b.end(),
                          [](auto x,auto y){return fold(x)==fold(y);});
    }
};
static TransliterationWrapper& GetIgnoreTranslWrapper() {
    static TransliterationWrapper t;
    return t;
}
struct CollatorWrapper {
    int compareString(const OUString& a,const OUString& b) { return a.compare(b); }
};
static CollatorWrapper& GetCollatorWrapper() {
    ++collators;
    static CollatorWrapper c;
    return c;
}
static size_t blocks251, requests251, visited251, rejected251;
#include "words.inc"

using List=SvxAutocorrWordList;
using Word=SvxAutocorrWord;
static void write(const OUString& s) {
    std::cout << s.size() << '|';
    std::cout.write(reinterpret_cast<const char*>(s.data()),s.size()*2);
}
static void record(const Word& w) {
    write(w.GetShort());
    write(w.GetLong());
    std::cout << w.IsTextOnly() << '\n';
}
static size_t query(const List& list, const OUString& text, int start, int end) {
    auto status=list.SearchWordsInList(text,start,end);
    size_t hits=0;
    if (status) {
        auto copy=*status;
        do {
            ++hits;
            std::cout << start << ' ';
            record(*status->GetAutocorrWord());
        } while (list.SearchWordsNext(text,start,end,*status));
        record(*copy.GetWordAtIter());
    }
    std::cout << "#" << hits << ":" << start << '\n';
    return hits;
}
static void imported() {
    for (const OUString& value : std::vector<OUString>{
             u"a", u"©", u"😀", u"\\U00010000", u"\\U0010ffff", u"ab", u"long",
             OUString(1,0), OUString(1,0xd800), OUString(1,0xdc00)}) {
        List list;
        Word key(u"literal",u"");
        list.LoadEntry(key.GetShort(),value,true);
        list.LoadEntry(key.GetShort(),u"duplicate",true);
        assert(list.ContainsPattern(key.GetShort()));
        auto removed=list.FindAndRemove(&key);
        assert(removed && removed->IsTextOnly() && removed->GetLong()==value);
        list.LoadEntry(key.GetShort(),value,true);
        assert(query(list,u"absent",0,6)==0);
        assert(query(list,u"literal",0,7)==1);
        assert(query(list,u"literal",0,7)==1);
        list.LoadEntry(u"other",value,false);
        list.LoadEntry(u"sorted",value,true);
        for (const auto& item:list.getSortedContent()) {
            assert(item.GetLong()==value);
            assert(item.IsTextOnly()==(item.GetShort()!=u"other"));
            record(item);
        }
        list.LoadEntry(u"after",value,true);
        assert(query(list,u"after",0,5)==1);
    }
    for (int len : {1, 2, 30, 31, 32, 64}) {
        List lengths;
        OUString colon(len, u'a');
        colon.front() = colon.back() = u':';
        OUString key(len, u'b');
        lengths.LoadEntry(colon, u"\U0001ffff", true);
        lengths.LoadEntry(key, u"\U00020000", true);
        lengths.LoadEntry(OUString(len, u'c'), u"plain", false);
        for (auto const& text : {colon, key, OUString(len, u'c')}) {
            OUString prefixed = u"x ";
            prefixed.append(text);
            for (int end : {len - 1, len, len + 1, len + 2})
                for (int start = 0; start <= end; ++start)
                    query(lengths, prefixed, start, end);
        }
        for (const auto& item : lengths.getSortedContent())
            record(item);
    }
    List demand;
    demand.LoadEntry(u"glyph",u"😀",true);
    demand.LoadEntry(u"unused",u"©",true);
    expanded = expandedBytes = 0;
    assert(query(demand,u"none",0,4)==0);
    assert(expanded==0);
    assert(query(demand,u"glyph",0,5)==1);
    assert(query(demand,u"glyph",0,5)==1);
#ifdef CHECK_PACKED251
    assert(expanded==1 && expandedBytes==14);
#endif
    assert(demand.getSortedContent().size()==2);
#ifdef CHECK_PACKED251
    assert(expanded==2 && expandedBytes==26);
#endif
    List patterns;
    patterns.LoadEntry(u".*fox",u"🐾",true);
    patterns.LoadEntry(u"red.*",u"R",true);
    patterns.LoadEntry(u"redfox",u"🦊",true);
    assert(query(patterns,u"redfox",0,6)>=1);
    assert(query(patterns,u"bluefox",0,7)>=1);
    assert(query(patterns,u"redbird ",0,7)>=1);
}
static void churn251() {
    List list;
    std::vector<OUString> keys;
    for (unsigned i=0;i<4096;++i) {
        auto text = std::to_string(i);
        keys.emplace_back(text.begin(),text.end());
    }
    for (int round=0;round<2;++round) {
        auto first=list.Insert(Word(keys.front(),u"original"));
        assert(first);
        for (size_t i=1;i<keys.size();++i)
            list.LoadEntry(keys[i],u"x",true);
        assert(first->GetShort()==keys.front() && first->GetLong()==u"original");
        size_t allocated=requests251;
        for (size_t i=1;i<keys.size();i+=2) {
            Word key(keys[i],u"");
            auto removed=list.FindAndRemove(&key);
            assert(removed && removed->GetLong()==u"x");
        }
        for (size_t i=1;i<keys.size();i+=2)
            list.LoadEntry(keys[i],u"y",true);
        assert(requests251==allocated && first->GetLong()==u"original");
#ifdef CHECK_PACKED251
        assert(blocks251 && blocks251 < keys.size()/8);
#endif
        if (round) {
            assert(list.getSortedContent().size()==keys.size());
            assert(!blocks251);
        }
        list.DeleteAndDestroyAll();
        assert(!blocks251 && list.empty());
    }
}
static void cases() {
    imported();
    List list;
    assert(list.empty());
    assert(!list.ContainsPattern(u"unused"));
    for (auto key:{u"plain",u"1/2",u":smile:",u"かな",u"wide",u"two words",u"red.*",
                   u".*fox",u".*abc.*",u"redfox",u":x:",u":x",u"mix",u"foo mix"})
        assert(list.Insert(Word(key,u"new",false)));
    assert(!list.Insert(Word(u"plain",u"ignored")));
    assert(list.ContainsPattern(u"plain"));
    assert(!list.ContainsPattern(u"other"));
    for (int sorted=0;sorted<2;++sorted) {
        if (sorted) for (auto& w:list.getSortedContent()) record(w);
        assert(query(list,u"plain",0,5)==1);
        assert(query(list,u"1/2/14",0,3)==0);
        assert(query(list,u":smile:",0,6)==1);
        assert(query(list,u"カナ",0,2)==1);
        assert(query(list,u"ｗｉｄｅ",0,4)==1);
        assert(query(list,u"two words",4,9)==1);
        assert(query(list,u"foxfox",0,6)>=1);
        assert(query(list,u"redfox",0,6)==1);
        assert(query(list,u"xxabcabc ",0,8)>=1);
        assert(query(list,u"redbird ",0,7)==1);
        for (auto text:{u"foo mix",u"abcabc",u":x:",u"foo :x:",u"plain plain",u"foo\u00a0mix",
                        u"foo\tmix",u"foo\x0001mix",u"foo\u2011mix",u"",u"plain other"}) {
            int n=std::char_traits<char16_t>::length(text);
            for(int i=0;i<=n;++i) for(int j=0;j<=i;++j) query(list,text,j,i);
        }
        Word plain(u"plain",u"");
        auto removed=list.FindAndRemove(&plain);
        assert(removed && removed->GetLong()==u"new" && !removed->IsTextOnly());
        assert(!list.ContainsPattern(u"plain") && !list.FindAndRemove(&plain));
        assert(list.Insert(*removed));
    }
    list.DeleteAndDestroyAll();
    assert(list.empty());
    list.LoadEntry(u"new",u"entry",true);
    assert(query(list,u"new",0,3)==1);
}
static OUString readString(std::istream& in) {
    uint32_t n=0;
    in.read(reinterpret_cast<char*>(&n),4);
    assert(in && n<1000000);
    OUString s(n,u'\0');
    in.read(reinterpret_cast<char*>(s.data()),n*2);
    assert(in);
    return s;
}
int main(int argc,char** argv) {
    cases();
    churn251();
    for(int a=1;a<argc;++a) {
        std::ifstream in(argv[a],std::ios::binary);
        List list;
        std::vector<OUString> keys;
        size_t inserted=0, searched=0;
        expanded=expandedBytes=0;
        while(in.peek()!=EOF) {
            auto key=readString(in);
            auto value=readString(in);
            keys.push_back(key);
            inserted+=!list.ContainsPattern(key);
            list.LoadEntry(key,value,true);
        }
        assert(inserted>500);
        for (auto& key:keys) assert(list.ContainsPattern(key));
        size_t initial=expanded;
        slices=comparisons=collators=visited251=rejected251=0;
        for(int sorted=0;sorted<2;++sorted) {
            if (sorted) {
                searched=expanded;
                for (auto& w:list.getSortedContent()) record(w);
            }
            for (auto text:{u"example",u"nothing",u"the",u"no",u":smile:",u"1/2/",u"x",u"two words"})
                for (int repeat=0;repeat<2;++repeat)
                    query(list,text,0,std::char_traits<char16_t>::length(text));
            for(size_t j=0;j<keys.size();j+=31) {
                const auto& s=keys[j];
                query(list,s,0,s.getLength());
                query(list,s,0,std::max(0,s.getLength()-1));
            }
        }
        std::cerr << a << ' ' << inserted << ' ' << comparisons << ' ' << slices << ' ' << collators
                  << ' ' << initial << ' ' << searched << ' ' << expanded << ' ' << expandedBytes << ' ' << visited251 << ' ' << rejected251 << '\n';
    }
}
