// SPDX-License-Identifier: MPL-2.0
#include <sstream>
static std::string result(const List& list,const OUString& s,int start,int end)
{
    std::ostringstream out;
    auto old = std::cout.rdbuf(out.rdbuf());
    query(list,s,start,end);
    std::cout.rdbuf(old);
    return out.str();
}

int main()
{
    using namespace StockCorrections251;
    List original;
    words(original);
    auto eager = requests251;
    assert(eager);
    List stock;
    bindStock251(stock);
    assert(!stock.empty());
    size_t queries = 0;
    auto compare = [&](const OUString& s,int start,int end) {
        MatchText251 cache;
        bool candidate = stockCandidate251(stock,cache,s,start,end);
        auto expected = result(original,s,start,end);
        if (!candidate)
            assert(expected=="#0:"+std::to_string(start)+"\n");
        ++queries;
    };
    for (size_t i=0;i<std::size(DocumentListIds);i+=2) {
        if (!DocumentListIds[i] || !DocumentListIds[i+1]) continue;
        auto key = word(DocumentListIds[i]);
        assert(stock.ContainsPattern(key));
        compare(key,0,key.getLength());
        if (key.back()==':') compare(key,0,key.getLength()-1);
    }
    for (OUString s : {u"Sunstorm ",u"Second page",u"test",u"no match",u"☀",u"SS2"}) {
        assert(!stock.ContainsPattern(s));
        assert(result(original,s,0,s.getLength())==result(stock,s,0,s.getLength()));
    }
    assert(requests251==eager);
    for (OUString s : {u"1/2/14",u"foo -> bar",u"text...",u"ｗｉｄｅ",u"：ｓｍｉｌｅ：",
                       u"foo (C)",u"bar (tm)",u"fox<-",u"",u"foo :smile:",u"abc\u00a0(C)"}) {
        for (int i=0;i<=s.getLength();++i)
            for (int j=0;j<=i;++j) compare(s,j,i);
        List fresh;
        bindStock251(fresh);
        assert(result(original,s,0,s.getLength())==result(fresh,s,0,s.getLength()));
    }
    failPage=3;
    try { stock.getSortedContent(); assert(false); } catch (const std::bad_alloc&) {}
    failPage=0;
    assert(stock.ContainsPattern(u".*..."));
    for (size_t i=0;i<std::size(DocumentListIds);i+=2) {
        if (!DocumentListIds[i] || !DocumentListIds[i+1]) continue;
        auto key = word(DocumentListIds[i]);
        assert(result(original,key,0,key.getLength())==result(stock,key,0,key.getLength()));
    }
    List changed;
    bindStock251(changed);
    Word key(u".*...",u"");
    assert(changed.FindAndRemove(&key));
    assert(!changed.ContainsPattern(key.GetShort()));
    assert(changed.Insert(key));
    assert(changed.ContainsPattern(key.GetShort()));
    changed.DeleteAndDestroyAll();
    bindStock251(changed);
    changed.LoadEntry(u"extra",u"more",true);
    assert(changed.ContainsPattern(u"extra"));
    assert(changed.getSortedContent().size()==original.getSortedContent().size()+1);
    changed.DeleteAndDestroyAll();
    bindStock251(changed);
    changed.DeleteAndDestroyAll();
    assert(changed.empty());
    std::cout << queries << " probes, original pages " << eager
              << ", stock misses 0 pages, iteration, edits, failure and retry passed\n";
}
