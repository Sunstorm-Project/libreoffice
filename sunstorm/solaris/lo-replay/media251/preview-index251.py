"""Keep exact 8-bit indices only for disk-backed, low-color Draw previews."""
from pathlib import Path


def adapt(src):
    def change(old, new):
        nonlocal src
        if src.count(old) != 1:
            raise ValueError('review Draw preview lifetime: '+old)
        src = src.replace(old, new)
    change('#include <bitset>', '''#include <bitset>
#include <cstring>
#include <salbmp.hxx>
#include <vcl/BitmapBuffer.hxx>''')
    key = 'class BitmapCache::CacheEntry'
    change(key,Path(__file__).with_name('preview-index251.inc').read_text()+'\n'+key)
    change('    Bitmap maPreview;', '''    Bitmap maPreview;
    std::shared_ptr<const PreviewIndex251> mpIndex251;''')
    change('    const Bitmap& GetPreview() const { return maPreview; }','''    Bitmap GetPreview() const {
        return mpIndex251 ? mpIndex251->expand() : maPreview;
    }
    void Index251() {
        if (!mpReplacement || maPreview.IsEmpty()) return;
        auto index = std::make_shared<PreviewIndex251>(maPreview);
        if (!index->index(maPreview)) return;
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"indexed251 colors=%u bytes=%ld\\n",index->count,long(index->bytes()));
        mpIndex251 = std::move(index);
        maPreview.SetEmpty();
    }''')
    change('if (mpReplacement) mpCompressor=codec;',
           'if (mpReplacement) { mpCompressor=codec; Index251(); }')
    change('    return ! maPreview.IsEmpty();','    return mpIndex251 || !maPreview.IsEmpty();')
    change('        maPreview = rEntry.maPreview;', '''        maPreview = rEntry.maPreview;
        mpIndex251 = rEntry.mpIndex251;''')
    change('    nSize += maPreview.GetSizeBytes();',
           '    nSize += mpIndex251 ? mpIndex251->bytes() : maPreview.GetSizeBytes();')
    change('    maPreview = rPreview;', '''    mpIndex251.reset();
    maPreview = rPreview;''')
    change('    if (  maPreview.IsEmpty())','''    if (mpIndex251 && mpReplacement)
    {
        mpIndex251.reset();
        maMarkedPreview.SetEmpty();
        return;
    }
    if (  maPreview.IsEmpty())''')
    change('mpCompressor != nullptr && maPreview.IsEmpty()', 'mpCompressor != nullptr && !HasPreview()')
    change('        if ( ! mpCompressor->IsLossless())','''        if (disk251()) Index251();
        if ( ! mpCompressor->IsLossless())''')
    return src
