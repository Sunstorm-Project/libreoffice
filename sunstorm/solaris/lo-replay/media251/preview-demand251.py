"""SS2 Draw preview experiment. Preserve requests from explicit consumers."""
from pathlib import Path
base=Path('/src/sd/source/ui/slidesorter/cache')
objects=Path('pages251.list').read_text()
for unit in ('SlsRequestFactory','SlsQueueProcessor'):
    src=(base/(unit+'.cxx')).read_text()
    if unit=='SlsRequestFactory':
        marker='    // Add the requests for the non-visible pages.'
        changes='''    // Only the whole-cache refresh is speculative. Individual requests
    // (including a clipboard preview of a nonvisible page) remain valid.
    if (const char* mode = std::getenv("SST251_PREVIEW_VISIBLE"))
        if (mode[0]=='1' && !mode[1]) return;
'''
    else:
        marker='                mpCache->SetBitmap (pSdPage, aPreview, ePriorityClass!=NOT_VISIBLE);'
        changes='''                if (std::getenv("SST251_PREVIEW_TRACE"))
                    std::fprintf(stderr,"preview251 page=%d offscreen=%d width=%d height=%d super=%d bytes=%llu\\n",
                        int(pSdPage->GetPageNum()), int(ePriorityClass==NOT_VISIBLE),
                        int(aPreview.GetSizePixel().Width()), int(aPreview.GetSizePixel().Height()),
                        int(mbDoSuperSampling), static_cast<unsigned long long>(aPreview.GetSizeBytes()));
'''
    assert src.count(marker)==1
    Path(unit+'251.cxx').write_text('#include <cstdlib>\n#include <cstdio>\n'+src.replace(marker,changes+marker))
    old='/tmp/check/workdir/CxxObject/sd/source/ui/slidesorter/cache/'+unit+'.o'
    assert objects.split().count(old)==1
    objects=objects.replace(old,'/out/media251/'+unit+'251.o')
Path('preview-demand251.list').write_text(objects)
