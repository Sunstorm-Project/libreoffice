// SPDX-License-Identifier: MPL-2.0
// Compile with the generated cache method and weighted LRU. The device
// and glyphs expose ownership and count layout requests without X.
#include <cassert>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include "trial.hxx"
using sal_Int32 = int;
namespace tools {
using Long = int;
template<typename T> struct DeleteOnDeinit {
    std::optional<T> data;
    explicit DeleteOnDeinit(int cap) {data.emplace(cap);}
    T* get() {return &*data;}
};
}
namespace comphelper { bool IsFuzzing(){return false;} }
namespace officecfg::Office::Common::Cache::Font::GlyphsCacheSize {
int get() {return 262144;}
}
template<class T> using VclPtr = T*;
namespace o3tl {
template<class T> void hash_combine(size_t& h,T v) { h ^= v+0x9e3779b9u+(h<<6)+(h>>2); }
}
#include "range.inc"
struct OUString {
    int id, length;
    int getLength() const {return length;}
    bool operator==(const OUString&) const = default;
};
namespace vcl::text {
enum ComplexTextLayoutFlags { BiDiStrong=1 };
struct TextLayoutCache {
    static std::shared_ptr<TextLayoutCache> Create(OUString) {return {};}
};
}
struct Point { int x,y; };
enum SalLayoutFlags { GlyphItemsOnly };
struct SalLayoutGlyphs {
    std::shared_ptr<int> handle;
    bool fallback=false;
    bool IsValid() const {return !!handle;}
    void Invalidate(){handle.reset();}
    const int* Impl(int level) const {return !level || fallback ? handle.get() : nullptr;}
};
struct SalLayout {
    int bytes;
    bool fallback;
    SalLayoutGlyphs GetGlyphs() const {return {std::make_shared<int>(bytes),fallback};}
};
static int layouts, subsets, probes;
struct OutputDevice {
    int mode=1;
    bool fallback=false;
    int GetLayoutMode() const {return mode;}
    std::unique_ptr<SalLayout> ImplLayout(OUString text,int,int len,Point,int,int,int,
            SalLayoutFlags,const vcl::text::TextLayoutCache*) const {
        ++layouts;
        if (text.id<0) return {};
        return std::make_unique<SalLayout>(len*40,fallback);
    }
};
SalLayoutGlyphs makeGlyphsSubset(const SalLayoutGlyphs&,const OutputDevice*,OUString,int,int len) {
    ++subsets;
    if (len==13) return {};
    return {std::make_shared<int>(len*40)};
}
void checkGlyphsEqual(const SalLayoutGlyphs& a,const SalLayoutGlyphs& b) {
    assert(*a.handle==*b.handle);
}
struct CachedGlyphsKey {
    OUString text;
    int index,len,width,layoutMode;
    size_t hashValue;
    CachedGlyphsKey(const OutputDevice* d,OUString s,int i,int n,int w)
        :text(s),index(i),len(n),width(w),layoutMode(d->mode),
         hashValue(size_t(w)^rangeHash251(i,n)) {++probes;}
    bool operator==(const CachedGlyphsKey&) const = default;
};
struct GlyphHash {size_t operator()(const CachedGlyphsKey& k) const {return k.hashValue;}};
struct Charge {
    static size_t keyBytes(const CachedGlyphsKey& k){return 2*k.text.length;}
    size_t operator()(const SalLayoutGlyphs& g) const {return 32+(g.handle?*g.handle:0);}
};
struct SalLayoutGlyphsCache {
    using GlyphsCache=o3tl::lru_map<CachedGlyphsKey,SalLayoutGlyphs,GlyphHash,
                                   std::equal_to<CachedGlyphsKey>,Charge>;
    GlyphsCache mCachedGlyphs;
    explicit SalLayoutGlyphsCache(int cap):mCachedGlyphs(cap){}
    static SalLayoutGlyphsCache* self();
    void clear();
    std::optional<CachedGlyphsKey> mLastSubstringKey;
    const SalLayoutGlyphs* GetLayoutGlyphs(const OutputDevice* const&,const OUString&,
        int,int,int,int,int,const vcl::text::TextLayoutCache*);
    std::optional<CachedGlyphsKey> mLastTemporaryKey;
    SalLayoutGlyphs mLastTemporaryGlyphs;
    bool mbCacheGlyphsWhenDoingFallbackFonts=false;
    const SalLayoutGlyphs* GetLayoutGlyphs(const OutputDevice* const&,const OUString&,
        int,int,int=0,const vcl::text::TextLayoutCache* = nullptr);
};
#include "owner.inc"
#include "lookup.inc"
int main() {
    OutputDevice d;
    auto& c=*SalLayoutGlyphsCache::self();
    OUString label{1,10},big{2,10000},other{3,10000};
    auto get=[&](OUString s,int pos,int len){return c.GetLayoutGlyphs(&d,s,pos,len);};
    auto* saved=get(label,0,10);
    assert(saved && layouts==1);
    auto charge=c.mCachedGlyphs.total_size();
    assert(get(label,2,4) && subsets==1 && probes==2);
    assert(get(label,2,4) && subsets==1);
    auto* large=get(big,0,10000);
    std::weak_ptr<int> handle=large->handle;
    int count=layouts;
    assert(large==get(big,0,10000) && layouts==count);
    assert(c.mCachedGlyphs.total_size()==charge && c.mCachedGlyphs.size()==1);
    assert(get(label,0,10)==saved && handle.expired());
    // A miss on the second probe must restore the partial key.
    assert(get(other,1,6));
    count=layouts;
    assert(get(other,1,6) && layouts==count);
    assert(get(other,0,10000) && layouts==count+1);
    // Writer uses this overload for successive portions with common
    // shaping context. A failed slice must leave the context reusable.
    c.clear();
    saved=get(label,0,10);
    count=layouts;
    std::weak_ptr<int> previous;
    for (int pos=0;pos<10000;pos+=100) {
        auto* slice=c.GetLayoutGlyphs(&d,big,0,10000,pos,pos+100,0,nullptr);
        assert(slice && *slice->handle==4000 && previous.expired());
        previous=slice->handle;
    }
    std::cerr << "full layouts for 100 successive slices: " << layouts-count << '\n';
    assert(!c.GetLayoutGlyphs(&d,big,0,10000,0,13,0,nullptr));
    assert(c.GetLayoutGlyphs(&d,big,0,10000,1,3,0,nullptr));
    assert(layouts==count+1);
    assert(get(label,0,10)==saved && previous.expired());
    assert(c.GetLayoutGlyphs(&d,big,0,10000,3,5,0,nullptr));
    previous=c.GetLayoutGlyphs(&d,big,0,10000,5,7,0,nullptr)->handle;
    c.clear();
    assert(previous.expired() && !c.mLastTemporaryKey && !c.mLastTemporaryGlyphs.handle);
    saved=get(label,0,10);
    // An independent cache must not release the singleton's result.
    auto* held=c.GetLayoutGlyphs(&d,big,0,10000,5,7,0,nullptr);
    previous=held->handle;
    {
        SalLayoutGlyphsCache separate(2048);
        assert(separate.GetLayoutGlyphs(&d,big,0,10000,6,10,0,nullptr));
        separate.clear();
        assert(!previous.expired() && *held->handle==80);
    }
    assert(get(label,0,10)==saved && previous.expired());
    count=layouts;
    d.fallback=true;
    assert(get({4,4},0,4) && get({4,4},0,4) && layouts==count+2);
    assert(!get({-1,4},0,4) && !get({-1,4},0,4) && layouts==count+3);
    charge=c.mCachedGlyphs.total_size();
    assert(!get({-2,160000},2,4) && c.mCachedGlyphs.total_size()==charge);
    assert(get(label,0,10)==saved);
}
