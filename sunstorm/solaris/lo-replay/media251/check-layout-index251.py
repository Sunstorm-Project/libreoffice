# SPDX-License-Identifier: MPL-2.0
"""Compare real weighted LRU implementations with deliberately colliding keys."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'layout-index251.py'))
budget = runpy.run_path(str(here.parent/'cache-budget.py'))
original = budget['charge_keys']((Path(sys.argv[1])/budget['lru']).read_text())
code = r'''
#include <memory>
#include <iostream>
#include <cstdint>
#include <string>
#include "control.hxx"
#include "trial.hxx"

static int copies;
struct Key {
    int id;
    std::shared_ptr<int> font;
    std::u16string text;
    Key(int v,const std::shared_ptr<int>& owner,int length)
        : id(v),font(owner),text(length,u'x') {}
    Key(const Key& k):id(k.id),font(k.font),text(k.text){++copies;}
    Key(Key&&)=default;
    bool operator==(const Key& other) const {return id==other.id;}
};
struct Hash {
    size_t operator()(const Key& k) const {
        return k.id%7;
    }
};
struct Cost {
    static size_t keyBytes(const Key& k){return k.text.size()*2;}
    size_t operator()(int v) const {return 1+(v&15);}
};
using Left=control::lru_map<Key,int,Hash,std::equal_to<Key>,Cost>;
using Right=o3tl::lru_map<Key,int,Hash,std::equal_to<Key>,Cost>;
static_assert(sizeof(Left)==sizeof(Right) && alignof(Left)==alignof(Right));
static_assert(!std::is_copy_constructible_v<Right> && !std::is_copy_assignable_v<Right>);

#ifdef __cpp_lib_memory_resource
struct Resource final : std::pmr::memory_resource {
    size_t live=0;
    int remaining=-1;
    void* do_allocate(size_t n,size_t a) override {
        if (!remaining) throw std::bad_alloc();
        if (remaining>0) --remaining;
        void* p=std::pmr::new_delete_resource()->allocate(n,a);
        live+=n;
        return p;
    }
    void do_deallocate(void* p,size_t n,size_t a) override {
        live-=n;
        std::pmr::new_delete_resource()->deallocate(p,n,a);
    }
    bool do_is_equal(const std::pmr::memory_resource& r) const noexcept override {
        return this==&r;
    }
};
#endif

int main(){
    auto a=std::make_shared<int>(0),b=std::make_shared<int>(0);
#ifdef __cpp_lib_memory_resource
    Resource l,r;
    {
    Left before(100000,&l);
    Right after(100000,&r);
#else
    {
    Left before(100000);
    Right after(100000);
#endif
    auto check=[&]{
        assert(before.size()==after.size() && before.total_size()==after.total_size());
        assert(a.use_count()==1+2*long(before.size()));
        assert(b.use_count()==1+long(after.size()));
        auto i=before.begin();
        for (auto j=after.begin();j!=after.end();++j,++i) {
            assert(i!=before.end() && i->first.id==j->first.id);
            assert(i->first.text==j->first.text && i->second==j->second);
        }
        assert(i==before.end());
    };
    for(int i=0;i<300;++i) {
        before.insert({Key(i,a,24),i});
        copies=0;
        after.insert({Key(i,b,24),i});
        assert(!copies);
    }
    check();
#ifdef __cpp_lib_memory_resource
    std::cout<<"300 model keys, host PMR live bytes "<<l.live<<" -> "<<r.live<<"\n";
    assert(r.live<l.live);
    for(int fail=0;fail<2;++fail){
        r.remaining=fail;
        try {after.insert({Key(4096,b,2),3});assert(false);}
        catch(const std::bad_alloc&) {}
        r.remaining=-1;
        check();
    }
#endif
    uint32_t state=42;
    for(int step=0;step<30000;++step) {
        state=state*1664525u+1013904223u;
        int id=(state>>11)%220, n=(state>>19)%27;
        if(step%613==0){
            before.clear(); after.clear();
        } else if(step%59==0){
            size_t cap=1+(state%7000);
            before.setMaxSize(cap); after.setMaxSize(cap);
        } else if(step%37==0) {
            auto pred=[id](const auto& item){return (item.first.id+id)%13==0;};
            before.remove_if(pred); after.remove_if(pred);
        } else if(step%3==0) {
            auto x=before.find(Key(id,a,0)),y=after.find(Key(id,b,0));
            assert((x==before.end())==(y==after.end()));
        } else if(step%2) {
            before.insert({Key(id,a,n),step});after.insert({Key(id,b,n),step});
        } else {
            Left::key_value_pair_t x{Key(id,a,n),step},y{Key(id,b,n),step};
            before.insert(x); after.insert(y);
        }
        check();
    }
    after.clear();
    after.setMaxSize(64);
    assert(after.admitLayout251({Key(22,b,30),3}));
    assert(after.total_size()==64);
    Right::key_value_pair_t incoming{Key(22,b,0),4};
    assert(!after.admitLayout251(std::move(incoming)));
    assert(incoming.first.font==b && after.begin()->second==3);
    incoming.first.font.reset();
    assert(after.admitLayout251({Key(22,b,100),1}));
    assert(after.total_size()==62 && after.begin()->first.text.size()==30);
    assert(!after.admitLayout251({Key(29,b,32),0}));
    assert(after.size()==1 && after.begin()->first.id==22);
    before.clear();after.clear();
    before.setMaxSize(1); after.setMaxSize(1);
    before.insert({Key(4000,a,5000),0});after.insert({Key(4000,b,5000),0});
    check();
    }
    assert(a.use_count()==1 && b.use_count()==1);
#ifdef __cpp_lib_memory_resource
    assert(!l.live && !r.live);
#endif
    o3tl::lru_map<int,int> plain(1);
    plain.insert({7,4});plain.insert({8,6});assert(plain.size()==1);
    std::cout<<"30000 weighted operations, ownership, rollback and destruction passed\n";
}
'''
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'control.hxx').write_text(original.replace('namespace o3tl','namespace control'))
    (root/'trial.hxx').write_text(api['compact'](original))
    binary = root/'exercise'
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Wextra','-Werror','-DDBG_UTIL',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',binary],input=code,text=True,cwd=root,check=True)
    subprocess.run([binary],check=True)
    src = Path(sys.argv[1]).resolve()
    generated = root/'generated'
    generated.mkdir()
    (generated/budget['lru']).parent.mkdir(parents=True)
    (generated/budget['lru']).write_text(original)
    runpy.run_path(str(here/'script-runs251.py'))['apply'](src,generated)
    assert (generated/budget['lru']).read_bytes()==(root/'trial.hxx').read_bytes()
    text = (generated/'impglyphitem.cxx').read_text()
    first = text.index('static size_t rangeHash251(')
    marker = 'const SalLayoutGlyphs* SalLayoutGlyphsCache::GetLayoutGlyphs('
    lookup = text.index(marker,first)
    (root/'range.inc').write_text(text[first:lookup])
    end = text.index('void SalLayoutGlyphsCache::SetCacheGlyphsWhenDoingFallbackFonts',lookup)
    (root/'lookup.inc').write_text(text[lookup:end])
    owner = text.index('namespace {\nstruct LayoutOwner251')
    (root/'owner.inc').write_text(text[owner:text.index('static UBiDiDirection getBiDiDirection')])
    for mode in ([],['-DDBG_UTIL']):
        subprocess.run(['c++','-std=c++20','-O1','-Wall','-Wextra','-Werror',*mode,
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-I'+tmp,here/'check-glyph-admission251.cxx','-o',binary],check=True)
        subprocess.run([binary],check=True)
    print('Glyph admission, temporary lifetime, ranges, fallback and failures passed')
