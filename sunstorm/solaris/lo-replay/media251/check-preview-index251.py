"""Exercise the generated Draw cache methods with memory and disk test doubles."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

headers = r'''
#include <algorithm>
#include <unistd.h>
#include <mutex>
#include <fcntl.h>
#include <cerrno>
#include <bitset>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <vector>
using sal_uInt8 = uint8_t;
using sal_uInt16 = uint16_t;
using sal_uInt32 = uint32_t;
using sal_Int32 = int32_t;
struct Size {
    long w=0,h=0;
    long Width() const {return w;}
    long Height() const {return h;}
    bool operator==(const Size&) const = default;
};
using MapMode = int;
namespace vcl { enum class PixelFormat {N32_BPP}; }
enum class ScanlineDirection {TopDown, BottomUp};
enum class ScanlineFormat {NONE, N32BitTcArgb, N32BitTcXrgb};
enum class BitmapAccessMode {Read, Write};
struct BitmapBuffer {
    sal_uInt8* mpBits;
    unsigned mnBitCount;
    long mnWidth,mnHeight;
    ScanlineDirection meDirection;
    unsigned mnScanlineSize;
    ScanlineFormat meFormat;
};
static int outstanding;
struct SalBitmap {
    std::vector<sal_uInt8> storage;
    BitmapBuffer buffer;
    SalBitmap(Size size) : storage(1+4*size.w*size.h),
        buffer{storage.data()+1,32,size.w,size.h,ScanlineDirection::TopDown,
               unsigned(4*size.w),ScanlineFormat::N32BitTcArgb} {}
    BitmapBuffer* AcquireBuffer(BitmapAccessMode) { ++outstanding; return &buffer; }
    void ReleaseBuffer(BitmapBuffer* b,BitmapAccessMode) { assert(b==&buffer); --outstanding; }
};
struct Bitmap {
    Size size,pref;
    MapMode map = 0;
    std::shared_ptr<SalBitmap> obj;
    Bitmap() = default;
    Bitmap(Size s,vcl::PixelFormat) : size(s), obj(std::make_shared<SalBitmap>(s)) {}
    const auto& ImplGetSalBitmap() const {return obj;}
    Size GetSizePixel() const {return size;}
    Size GetPrefSize() const {return pref;}
    MapMode GetPrefMapMode() const {return map;}
    void SetPrefSize(Size s){pref=s;}
    void SetPrefMapMode(MapMode m){map=m;}
    void SetEmpty(){*this=Bitmap();}
    bool IsEmpty() const {return !obj;}
    int GetSizeBytes() const {return obj ? 4*size.w*size.h : 0;}
};
struct BitmapReplacement { Bitmap saved; int GetMemorySize() const {return 0;} };
static int previewTemp251(char* path) { return mkstemp(path); }
'''
disk = Path(__file__).with_name('preview-disk251.inc').read_text()
headers += disk[disk.index('struct PreviewStore251'):disk.index('class PreviewStream251')]
headers += r'''
struct BitmapCompressor {
    std::shared_ptr<PreviewStore251> store = std::make_shared<PreviewStore251>();
    int writes=0,reads=0;
    bool badRead=false,badWrite=false;
    std::shared_ptr<BitmapReplacement> Compress(const Bitmap& b) {
        ++writes;
        assert(!b.IsEmpty());
        if(badWrite) return {};
        auto r=std::make_shared<PreviewRecord251>();
        r->saved=b;
        return r;
    }
    Bitmap Decompress(const BitmapReplacement& item) {
        ++reads;
        return badRead ? Bitmap() : item.saved;
    }
    bool IsLossless() const {return true;}
};
static bool disk251() {return true;}
static auto diskCodec251() {
    static auto codec=std::make_shared<BitmapCompressor>();
    return codec;
}
struct BitmapCache { class CacheEntry; };
'''
exercise = r'''
using Entry=BitmapCache::CacheEntry;
static Bitmap make(int colors, Size size = {95,123}) {
    Bitmap b(size,vcl::PixelFormat::N32_BPP);
    b.map=5; b.pref={137,219};
    for (int i=0;i<b.GetSizeBytes()/4;++i) {
        // Vary all four bytes, including the alpha byte. Deliberately
        // collide in the hash for colors with matching 16-bit halves.
        uint32_t word=uint32_t(i%colors)*65537u;
        std::memcpy(b.obj->buffer.mpBits+4*i,&word,4);
    }
    return b;
}
static void eq(const Bitmap& a,const Bitmap& b) {
    assert(a.size==b.size && a.pref==b.pref && a.map==b.map);
    assert(a.obj && b.obj && a.obj->buffer.meFormat==b.obj->buffer.meFormat);
    assert(a.obj->storage==b.obj->storage && !outstanding);
}
int main() {
    auto disk=diskCodec251();
    for (auto format : {ScanlineFormat::N32BitTcArgb,ScanlineFormat::N32BitTcXrgb}) {
        for (int n : {1,2,3,33,255,256,257,1024}) {
            Bitmap original=make(n);
            original.obj->buffer.meFormat=format;
            Entry e(original,0,true);
            int writes=disk->writes,reads=disk->reads;
            e.Back251();
            const int bytes=e.GetMemorySize();
            assert((bytes<original.GetSizeBytes())==(n<=256));
            for (int i=0;i<5;++i) {
                eq(e.GetPreview(),original);
                e.Decompress();
            }
            assert(disk->writes==writes+(n>256) && disk->reads==reads);
            Entry other(1,false);
            other.Recycle(e);
            e.SetMarkedPreview(original);
            e.Compress(disk);
            assert(!e.HasPreview() && e.HasReplacement() && !e.GetMemorySize());
            eq(other.GetPreview(),original);
            e.Decompress();
            assert(bytes==e.GetMemorySize() && disk->reads==reads+(n>256));
            eq(e.GetPreview(),original);
            other.Invalidate();
            assert(!other.IsUpToDate() && !other.HasReplacement());
            eq(other.GetPreview(),original);
            auto changed=make(7);
            other.SetPreview(changed);
            other.Back251();
            eq(other.GetPreview(),changed);
            e.Compress(disk);
            disk->badRead=true;
            if(n<=256) assert(ftruncate(disk->store->fd,0)==0);
            e.Decompress();
            assert(!e.HasPreview() && !e.HasReplacement() && !e.IsUpToDate());
            disk->badRead=false;
        }
    }
    for (auto size : {Size{32,32},Size{513,512},Size{7,1000},Size{512,512}}) {
        auto original=make(11,size);
        Entry e(original,0,true);
        e.Back251();
        assert((e.GetMemorySize()<original.GetSizeBytes())==(size.w<=512 && size.w!=32));
        eq(e.GetPreview(),original);
    }
    for(int i=0;i<5;++i) {
        auto b=make(3);
        auto& buf=b.obj->buffer;
        if(i==0)buf.mnBitCount=24;
        if(i==1)buf.meDirection=ScanlineDirection::BottomUp;
        if(i==2)++buf.mnScanlineSize;
        if(i==3)buf.meFormat=ScanlineFormat::NONE;
        if(i==4)disk->store->used.set();
        Entry e(b,0,true);
        e.Back251();
        assert(e.GetMemorySize()==b.GetSizeBytes());
        eq(e.GetPreview(),b);
    }
    disk->store->used.reset();
    // Exactly 512 runs fit. With a 513th, the whole prefix must survive
    // conversion to literal indices, including the first and last pixel.
    for (int runs : {511,512,513}) {
        auto b=make(1,{runs*3,1});
        for (int i=0; i<runs*3; ++i)
            b.obj->buffer.mpBits[4*i] = (i/3)%2;
        PreviewIndex251 index(b);
        assert(index.index(b) && index.count==2);
        assert(index.payload==unsigned(runs*(runs>512 ? 3 : 2)));
        auto rec=index.save(disk->store);
        assert(rec && rec->bytes==8+index.payload);
        assert(index.bytes()==int(sizeof(index)+rec->bytes));
        eq(index.expand(),b);
        auto restored=PreviewIndex251::load(*rec);
        assert(restored);
        eq(restored->expand(),b);
    }
    {
        // A solid 95 by 123 image crosses rows and the 256-pixel limit.
        auto b=make(1);
        PreviewIndex251 index(b);
        assert(index.index(b) && index.count==1 && index.payload==92);
        auto rec=index.save(disk->store);
        assert(rec && rec->bytes==96);
        for (uint8_t len : {163,165}) {
            assert(rec->writeAt(94,&len,1));
            assert(!PreviewIndex251::load(*rec));
        }
        const uint8_t last[2]={164,1};
        assert(rec->writeAt(94,last,2));
        assert(!PreviewIndex251::load(*rec));
        auto meta=std::make_shared<PreviewMeta251>(index);
        rec->indexed=meta;
        for (unsigned bad : {0u,91u,1026u,11686u}) {
            meta->payload=bad;
            rec->bytes=4+bad;
            assert(!PreviewIndex251::load(*rec));
        }
    }
    {
        auto b=make(10);
        PreviewIndex251 index(b);
        assert(index.index(b));
        auto rec=index.save(disk->store);
        assert(rec && rec->bytes == 95*123+40 && rec->blocks.size()==1);
        auto restored=PreviewIndex251::load(*rec);
        assert(restored);
        eq(restored->expand(),b);
        uint8_t invalid=10;
        assert(rec->writeAt(40,&invalid,1));
        assert(!PreviewIndex251::load(*rec));
        --rec->bytes;
        assert(!PreviewIndex251::load(*rec));
        assert(!outstanding);
    }
    assert(disk->store->used.none());
    std::puts("16 exact format/color cases, 4 sizes, 5 exclusions/errors, 3 run boundaries, corrupt indices, runs and short records rejected");
}
'''

src = Path(sys.argv[1]).read_text()
begin = src.index('class PreviewAccess251')
body = src[begin:src.index('\n}\n\nclass BitmapCache::CacheEntry',begin)]
start = src.index('class BitmapCache::CacheEntry')
body += '\n'+src[start:src.index('\n};',start)+3]
body += '\n'+src[src.index('BitmapCache::CacheEntry::CacheEntry('):
                 src.index('} // end of namespace ::sd::slidesorter::cache')]
with TemporaryDirectory() as tmp:
    exe = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=headers+body+exercise,text=True,check=True)
    subprocess.run([exe],check=True)
