"""SS2 Draw preview experiment. Preserve requests from explicit consumers."""
from pathlib import Path
base=Path('/src/sd/source/ui/slidesorter/cache')
objects=Path('pages251.list').read_text()
for unit in ('SlsRequestFactory','SlsQueueProcessor','SlsBitmapCache','SlideSorterView'):
    folder='view' if unit=='SlideSorterView' else 'cache'
    src=(base.parent/folder/(unit+'.cxx')).read_text()
    def before(anchor,code):
        global src
        assert src.count(anchor)==1,anchor
        src=src.replace(anchor,code+anchor)
    if unit=='SlideSorterView':
        marker='            pCache->SetPreciousFlag('
        changes='''            const char* disk = std::getenv("SST251_PREVIEW_DISK");
            if (disk && disk[0]=='1' && !disk[1] && maVisiblePageRange.Min()>=0
                && (nIndex==maVisiblePageRange.Min()-1 || nIndex==maVisiblePageRange.Max()+1))
            {
                pCache->SetPreciousFlag(pDescriptor->GetPage(),true);
                pCache->RequestPreviewBitmap(pDescriptor->GetPage());
                continue;
            }
'''
        before('    for (int nIndex=0; nIndex<=nPageCount; ++nIndex)', '''
    if (std::getenv("SST251_PREVIEW_TRACE"))
        std::fprintf(stderr,"range251 first=%ld last=%ld count=%ld\\n",
            long(maVisiblePageRange.Min()),long(maVisiblePageRange.Max()),long(nPageCount));
''')
    elif unit=='SlsRequestFactory':
        marker='    // Add the requests for the non-visible pages.'
        changes='''    // Only the whole-cache refresh is speculative. Individual requests
    // (including a clipboard preview of a nonvisible page) remain valid.
    if (const char* mode = std::getenv("SST251_PREVIEW_DISK"))
        if (mode[0]=='1' && !mode[1]) return;
    if (const char* mode = std::getenv("SST251_PREVIEW_VISIBLE"))
        if (mode[0]=='1' && !mode[1]) return;
'''
    elif unit=='SlsBitmapCache':
        src="""#include <bitset>
#include <cerrno>
#include <fcntl.h>
#include <unistd.h>
#include <tools/stream.hxx>
#include <vcl/dibtools.hxx>
"""+src
        setup='    mpCacheCompactor = CacheCompactor::Create(*this,mnMaximalNormalCacheSize);'
        request='                mpCacheCompactor->RequestCompaction();'
        assert src.count(setup)==src.count(request)==1
        src=src.replace(setup,'').replace(request,"""
                if (!disk251()) {
                    if (!mpCacheCompactor) {
                        if (std::getenv("SST251_PREVIEW_TRACE"))
                            std::fprintf(stderr,"cache251 compactor-init\\n");
                        mpCacheCompactor=CacheCompactor::Create(*this,mnMaximalNormalCacheSize);
                    }
                    mpCacheCompactor->RequestCompaction();
                }""")
        before('class BitmapCache::CacheEntry',Path('preview-disk251.inc').read_text())
        before('    void SetPrecious (bool bIsPrecious)',"""
    void Back251() {
        if (!HasPreview() || mpReplacement) return;
        auto codec=diskCodec251();
        mpReplacement=codec->Compress(maPreview);
        if (mpReplacement) mpCompressor=codec;
        else if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 write-failed\\n");
    }
""")
        before('        UpdateCacheSize(rGuard, iEntry->second, ADD);',"""
        if (disk251()) iEntry->second.Back251();
    if (iEntry != mpBitmapContainer->end())
""")
        before('        if ( ! mpCompressor->IsLossless())',"""
        if (maPreview.IsEmpty() && disk251()) {
            Invalidate();
            return;
        }
""")
        # Drop a preview only on a visible-to-hidden transition. Explicit
        # requests for hidden pages still need their result in the cache.
        marker='            iEntry->second.SetPrecious(bIsPrecious);'
        changes='''            if (!bIsPrecious && disk251()) {
                if (iEntry->second.HasReplacement())
                    iEntry->second.Compress(diskCodec251());
                else {
                    mpBitmapContainer->erase(iEntry);
                    return;
                }
            }
            else if (!bIsPrecious)
                if (const char* mode = std::getenv("SST251_PREVIEW_EVICT"))
                    if (mode[0]=='1' && !mode[1])
                    {
                        mpBitmapContainer->erase(iEntry);
                        return;
                    }
'''
        end='\n}\n\n//===== CacheEntry '
        assert src.count(end)==1
        src=src.replace(end,'''
    if (std::getenv("SST251_PREVIEW_TRACE"))
        std::fprintf(stderr,"cache251 op=%s normal=%ld precious=%ld limit=%ld\\n",
            eOperation==ADD ? "add" : "remove", static_cast<long>(mnNormalCacheSize),
            static_cast<long>(mnPreciousCacheSize), static_cast<long>(mnMaximalNormalCacheSize));'''+end)
    else:
        marker='                mpCache->SetBitmap (pSdPage, aPreview, ePriorityClass!=NOT_VISIBLE);'
        changes='''                if (std::getenv("SST251_PREVIEW_TRACE"))
                    std::fprintf(stderr,"preview251 page=%d offscreen=%d width=%d height=%d super=%d bytes=%llu\\n",
                        int(pSdPage->GetPageNum()), int(ePriorityClass==NOT_VISIBLE),
                        int(aPreview.GetSizePixel().Width()), int(aPreview.GetSizePixel().Height()),
                        int(mbDoSuperSampling), static_cast<unsigned long long>(aPreview.GetSizeBytes()));
'''
    assert src.count(marker)==1
    src=src.replace(marker,changes+marker)
    if unit=='SlsBitmapCache':
        import runpy
        src=runpy.run_path(str(Path(__file__).with_name('preview-index251.py')))['adapt'](src)
    Path(unit+'251.cxx').write_text('#include <cstdlib>\n#include <cstdio>\n'+src)
    old='/tmp/check/workdir/CxxObject/sd/source/ui/slidesorter/'+folder+'/'+unit+'.o'
    assert objects.split().count(old)==1
    objects=objects.replace(old,'/out/media251/'+unit+'251.o')
Path('preview-demand251.list').write_text(objects)
