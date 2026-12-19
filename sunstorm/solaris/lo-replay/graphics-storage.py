"""Keep small repeated scalings in the SS2 LRU and release scaling inputs early."""
from pathlib import Path
import sys

unit = 'vcl/source/bitmap/BitmapScaleSuperFilter.cxx'
policy = '''// The scale cache key does not encode reflections. Only reuse small,
    // unreflected images. Bound the area without multiplying signed dimensions.
    const bool cacheable = !bHMirr && !bVMirr && nDstW <= 4096 / nDstH;'''


def transform(s):
    def replace(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError(old)
        s = s.replace(old, new)

    replace('#include <comphelper/threadpool.hxx>\n', '')
    replace('#include <algorithm>', '#include <algorithm>\n#include <cstdlib>')
    first = s.index('class ScaleTask : public comphelper::ThreadTask')
    last = s.index('void scaleUpPalette8bit(', first)
    replace(s[first:last], '')
    replace('    Bitmap aBitmap(rBitmap);\n    bool bRet = false;\n', '')
    replace('// check cache for a previously scaled version of this', policy)
    replace('aBitmap.ImplGetSalBitmap()', 'rBitmap.ImplGetSalBitmap()')
    replace('auto aFind = rCache.find(aKey);', 'auto aFind = cacheable ? rCache.find(aKey) : rCache.end();')
    replace('BitmapScopedReadAccess pReadAccess(aBitmap);', '''BitmapScopedReadAccess pReadAccess(rBitmap);
        if (!pReadAccess)
            return Bitmap();''')
    replace('aBitmap.getPixelFormat()', 'rBitmap.getPixelFormat()')
    replace('        if (pReadAccess && pWriteAccess)', '''        if (!pWriteAccess)
            return Bitmap();

        // Keep both coordinate maps and their weights out of palette conversion.''')
    first = s.index('            // We want to thread')
    last = s.index('    return Bitmap();\n\n}', first)
    replace(s[first:last]+'    return Bitmap();', '''            // Some downsampling kernels handle the last row of each strip
            // specially. Preserve those boundaries without waking worker threads.
            static const bool unsplit = std::getenv("VCL_NO_THREAD_SCALE") != nullptr;
            if (!unsplit && pReadAccess->Height() >= 512 && pReadAccess->Width() >= 512)
                vcl::bitmap::generateStripRanges<constScaleThreadStrip>(
                    0, nEndY, [&](sal_Int32 first, sal_Int32 last, bool) {
                        pScaleRangeFn(aContext, first, last);
                    });
            else
                pScaleRangeFn(aContext, 0, nEndY);
        }
        pWriteAccess.reset();
        pReadAccess.reset();
        rBitmap.AdaptBitCount(aOutBmp);
        if (aOutBmp.GetSizePixel() != Size(nDstW, nDstH))
            aOutBmp.Crop(tools::Rectangle(Point(0, 0), Point(nDstW, nDstH)));

        if (cacheable && aOutBmp.GetSizePixel() == Size(nDstW, nDstH)
            && rBitmap.ImplGetSalBitmap().get() == aKey.mpBitmap)
            rCache.insert(std::make_pair(aKey, aOutBmp));
        return aOutBmp;
    }''')
    return s


if __name__ == '__main__':
    path = Path(sys.argv[1])/unit
    path.write_text(transform(path.read_text()))
