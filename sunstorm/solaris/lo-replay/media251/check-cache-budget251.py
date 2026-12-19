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
    for key in ('schema', 'runs', 'glyphs', 'fonts'):
        dest = root/budget[key]
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_text(upstream(budget[key]))
    budget['adapt'](root)
    schema = (root/budget['schema']).read_text()
    ET.fromstring(schema)
    for name, (_, limit) in budget['limits'].items():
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
    (root/'lru.hxx').write_text(upstream('include/o3tl/lru_map.hxx'))
    cpp = r'''
#include <memory>
#include <vector>
#include "lru.hxx"
using CachedGlyphsKey = int;
using OUString = int;
struct SalLayoutGlyphsImpl : std::vector<int> {};
struct SalLayoutGlyphs {
    std::vector<SalLayoutGlyphsImpl> levels;
    const SalLayoutGlyphsImpl* Impl(unsigned i) const {
        return i < levels.size() ? &levels[i] : nullptr;
    }
};
struct SalLayoutGlyphsCache {
    struct GlyphsCost { size_t operator()(const SalLayoutGlyphs&) const; };
};
struct TextLayoutCache { std::vector<int> runs; };
''' + glyphs[glyphs.index('size_t SalLayoutGlyphsCache::GlyphsCost::'):
             glyphs.index('OUString SalLayoutGlyphsCache::getCacheName')] + runs[
             runs.index('struct TextLayoutCacheCost'):runs.index('struct TextLayoutCacheMap')] + r'''
int main() {
    using Cost = SalLayoutGlyphsCache::GlyphsCost;
    const size_t minimum = Cost{}(SalLayoutGlyphs{});
    assert(minimum > 0);
    o3tl::lru_map<int, SalLayoutGlyphs, std::hash<int>, std::equal_to<int>, Cost> c(3*minimum);
    for(int i=0;i<10000;++i) c.insert({i,{}});
    assert(c.size()==3 && c.total_size()==3*minimum);
    assert(c.find(9997)!=c.end());
    c.insert({10000,{}});
    assert(c.find(9998)==c.end());
    SalLayoutGlyphs big;
    big.levels.resize(2);
    big.levels[1].reserve(2048);
    assert(Cost{}(big)>=minimum+2048*sizeof(int));
    c.insert({10000,std::move(big)});
    assert(c.size()==1 && c.begin()->first==10000 && c.total_size()>3*minimum);
    c.insert({10001,{}});
    assert(c.size()==1 && c.total_size()==minimum);
    c.clear();
    assert(c.total_size()==0);
    auto text=std::make_shared<TextLayoutCache>();
    auto empty=TextLayoutCacheCost{}(text);
    assert(empty>0);
    text->runs.reserve(100);
    assert(TextLayoutCacheCost{}(text)==empty+text->runs.capacity()*sizeof(int));
}
'''
    binary = root/'cache'
    subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-x', 'c++',
                    '-', '-o', binary], cwd=root, input=cpp, text=True, check=True)
    subprocess.run([binary], check=True)
print('Schema, failed layouts, LRU eviction, oversized entries and reserved capacity passed')
