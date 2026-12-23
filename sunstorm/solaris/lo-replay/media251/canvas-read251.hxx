// SPDX-License-Identifier: MPL-2.0
// One read lock per paint. The native Motif callback normally walks a row
// left to right, but can start at any column or revisit an earlier row.
struct CanvasRead251
{
    BitmapScopedReadAccess access;
    const sal_uInt8* row = nullptr;
    int rowY = 0;
    int nextX = 0, sourceX = 0, remainder = 0;
    int step = 0, fraction = 0;

    CanvasRead251(const Bitmap& bitmap, int targetWidth, bool fit)
        : access(bitmap)
    {
        if (access && fit && targetWidth > 0 && targetWidth != access->Width())
        {
            step = access->Width() / targetWidth;
            fraction = access->Width() % targetWidth;
        }
    }

    unsigned long pixel(int x, int y, int width, int height, bool fit, bool mirror)
    {
        const int w = access->Width(), h = access->Height();
        if (fit && (width <= 0 || height <= 0))
            return 0;
        if (!row || rowY != y)
        {
            int sy = y;
            if (fit && height != h)
            {
                if (y >= height || y <= -height)
                    return 0;
                sy = static_cast<long long>(y) * h / height;
            }
            if (sy < 0 || sy >= h)
                return 0;
            rowY = y;
            row = access->GetScanline(sy);
            nextX = sourceX = remainder = 0;
        }

        if (fit)
        {
            if (x >= width || x <= -width)
                return 0;
            if (width != w)
            {
                // Retain truncation toward zero at a negative clipped edge.
                if (x < 0)
                    x = static_cast<long long>(x) * w / width;
                else
                {
                    if (x != nextX)
                    {
                        const auto offset = static_cast<long long>(x) * w;
                        sourceX = offset / width;
                        remainder = offset % width;
                    }
                    nextX = x + 1;
                    x = sourceX;
                    sourceX += step;
                    remainder += fraction;
                    if (remainder >= width)
                    {
                        remainder -= width;
                        ++sourceX;
                    }
                }
            }
            if (x < 0)
                return 0;
            if (mirror)
                x = w - 1 - x;
        }
        if (x < 0 || x >= w)
            return 0;
        auto c = access->GetColorFromData(row, x);
        return (static_cast<unsigned long>(c.GetAlpha()) << 24) | (c.GetRed() << 16)
               | (c.GetGreen() << 8) | c.GetBlue();
    }
};
