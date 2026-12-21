"""Run the generated memory cost functions against the pinned upstream LRU."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
budget = runpy.run_path(str(here.parent/'cache-budget.py'))


def upstream(name):
    return subprocess.check_output(['git', 'show', 'HEAD:'+name], cwd=here, text=True)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for key in ('schema', 'runs', 'glyphs', 'fonts', 'lru', 'glyph_header'):
        dest = root/budget[key]
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_text(upstream(budget[key]))
    budget['adapt'](root)
    schema = (root/budget['schema']).read_text()
    ET.fromstring(schema)
    for name, limit in [('GlyphsCacheSize', 262144), ('TextRunsCacheSize', 24576),
                        ('GraphicMemoryLimit', 1048576)]:
        prop = schema.split('<prop oor:name="'+name+'"', 1)[1].split('</prop>', 1)[0]
        assert '<value>'+str(limit)+'</value>' in prop
    try:
        budget['defaults'](schema)
    except ValueError:
        pass
    else:
        raise AssertionError('unmatched input accepted')
    glyphs = (root/budget['glyphs']).read_text()
    runs = (root/budget['runs']).read_text()
    (root/'lru.hxx').write_text((root/budget['lru']).read_text())
    hdr = (root/budget['glyph_header']).read_text()
    hook = hdr[hdr.index('static size_t keyBytes'):hdr.index('size_t operator()(const SalLayoutGlyphs&')]
    cpp = r'''
#include <memory>
#include <string>
#include <cstdio>
#include <vector>
#include "lru.hxx"
using sal_Unicode = char16_t;
struct OUString {
    int length;
    std::shared_ptr<std::u16string> payload{};
    int getLength() const {return length;}
};
struct CachedGlyphsKey {
    int id;
    OUString text;
    bool operator==(const CachedGlyphsKey& k) const { return id==k.id; }
};
struct Hash {
    size_t operator()(const CachedGlyphsKey& k) const {return k.id;}
};
struct SalLayoutGlyphsImpl : std::vector<int> {};
struct SalLayoutGlyphs {
    std::vector<SalLayoutGlyphsImpl> levels;
    const SalLayoutGlyphsImpl* Impl(unsigned i) const {
        return i < levels.size() ? &levels[i] : nullptr;
    }
};
struct SalLayoutGlyphsCache {
    struct GlyphsCost { '''+hook+''' size_t operator()(const SalLayoutGlyphs&) const; };
};
struct TextLayoutCache { std::vector<int> runs; };
''' + glyphs[glyphs.index('size_t SalLayoutGlyphsCache::GlyphsCost::'):
             glyphs.index('OUString SalLayoutGlyphsCache::getCacheName')] + runs[
             runs.index('struct TextLayoutCacheCost'):runs.index('struct TextLayoutCacheMap')] + r'''
int main() {
    using Cost = SalLayoutGlyphsCache::GlyphsCost;
    const size_t minimum = Cost{}(SalLayoutGlyphs{});
    assert(minimum > 0);
    using Cache=o3tl::lru_map<CachedGlyphsKey, SalLayoutGlyphs, Hash,
                               std::equal_to<CachedGlyphsKey>, Cost>;
    Cache c(3*minimum);
    for(int i=0;i<10000;++i) c.insert({{i,{0}}, {}});
    assert(c.size()==3 && c.total_size()==3*minimum);
    assert(c.find({9997,{0}})!=c.end());
    c.insert({{10000,{0}},{}});
    assert(c.find({9998,{0}})==c.end());
    SalLayoutGlyphs big;
    big.levels.resize(2);
    big.levels[1].reserve(2048);
    assert(Cost{}(big)>=minimum+2048*sizeof(int));
    c.insert({CachedGlyphsKey{10000,{0}},std::move(big)});
    assert(c.size()==1 && c.begin()->first.id==10000 && c.total_size()>3*minimum);
    c.insert({{10001,{0}},{}});
    assert(c.size()==1 && c.total_size()==minimum);
    c.clear();
    assert(c.total_size()==0);
    struct Previous {
        size_t operator()(const SalLayoutGlyphs& v) const {return Cost{}(v);}
    };
    using Control=o3tl::lru_map<CachedGlyphsKey, SalLayoutGlyphs, Hash,
                               std::equal_to<CachedGlyphsKey>, Previous>;
    auto probe=[](auto& cache){
        std::vector<std::weak_ptr<std::u16string>> refs;
        for(int i=0;i<512;++i){
            auto text=std::make_shared<std::u16string>(4096,u'x');
            refs.emplace_back(text);
            cache.insert({{i,{4096,text}},{}});
        }
        size_t live=0;
        for(auto& r:refs) live+=!r.expired();
        assert(live==cache.size());
        cache.clear();
        for(auto& r:refs) assert(r.expired());
        return live;
    };
    Control control(24576);
    Cache sized(24576);
    auto before=probe(control), after=probe(sized);
    assert(before>after && after==2);
    std::printf("Live 4096-unit strings: %zu -> %zu\n",before,after);
    for (int i=0;i<512;++i)
        sized.insert({{i,{4096}},{}});
    assert(sized.size()==2 && sized.total_size()==2*(8192+minimum));
    // Replacement must charge the retained key, even for an equivalent
    // alternate representation. Exercise both overloads and remove_if.
    Cache::key_value_pair_t pair{{511,{3}},{}};
    sized.insert(pair);
    sized.insert({{510,{99}},{}});
    assert(sized.total_size()==2*(8192+minimum));
    sized.remove_if([](auto& p){return p.first.id==511;});
    assert(sized.total_size()==8192+minimum);
    sized.setMaxSize(10);
    assert(sized.size()==0 && sized.total_size()==0);
    sized.insert({{1,{100000}},{}});
    assert(sized.size()==1 && sized.total_size()==200000+minimum);
    sized.clear();
    assert(TextLayoutCacheCost::keyBytes({4096})==8192);
    o3tl::lru_map<int,int> unweighted(1);
    unweighted.insert({1,1}); unweighted.insert({2,2});
    assert(unweighted.size()==1);
    struct ValueOnly { size_t operator()(int v) const { return v; } };
    o3tl::lru_map<int,int,std::hash<int>,std::equal_to<int>,ValueOnly> weighted(8);
    weighted.insert({1,4}); weighted.insert({2,5});
    assert(weighted.total_size()==5 && weighted.size()==1);
    auto text=std::make_shared<TextLayoutCache>();
    auto empty=TextLayoutCacheCost{}(text);
    assert(empty>0);
    text->runs.reserve(100);
    assert(TextLayoutCacheCost{}(text)==empty+text->runs.capacity()*sizeof(int));
}
'''
    binary = root/'cache'
    subprocess.run(['c++', '-std=c++20', '-DDBG_UTIL', '-Wall', '-Wextra', '-Werror', '-x', 'c++',
                    '-', '-o', binary], cwd=root, input=cpp, text=True, check=True)
    subprocess.run([binary], check=True)
print('Schema, failed layouts, LRU eviction, oversized entries and reserved capacity passed')
