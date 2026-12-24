// SPDX-License-Identifier: MPL-2.0
// Differential test of the production reader against the previous pixel
// formula. A bottom-up fixture makes a guessed row stride observable.
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>

using sal_uInt8 = std::uint8_t;

struct Color
{
    unsigned value;
    unsigned GetAlpha() const { return value >> 24; }
    unsigned GetRed() const { return value >> 16 & 255; }
    unsigned GetGreen() const { return value >> 8 & 255; }
    unsigned GetBlue() const { return value & 255; }
};

struct Bitmap
{
    int width, height;
    std::vector<sal_uInt8> bytes;
    Bitmap(int w, int h) : width(w), height(h), bytes((w + 3) * h)
    {
        unsigned i = 0;
        for (auto& c : bytes)
            c = (++i * 37) & 255;
    }
};

struct BitmapScopedReadAccess
{
    const Bitmap& bitmap;
    unsigned rows = 0;
    explicit BitmapScopedReadAccess(const Bitmap& b) : bitmap(b) {}
    BitmapScopedReadAccess* operator->() { return this; }
    explicit operator bool() const { return true; }
    int Width() const { return bitmap.width; }
    int Height() const { return bitmap.height; }
    const sal_uInt8* GetScanline(int y)
    {
        assert(y >= 0 && y < Height());
        ++rows;
        return bitmap.bytes.data() + (Height() - 1 - y) * (Width() + 3);
    }
    Color GetColorFromData(const sal_uInt8* line, int x)
    {
        assert(x >= 0 && x < Width());
        return {line[x] * 0x1020305u};
    }
};

#include "canvas-read251.hxx"

int main()
{
    unsigned checks = 0;
    for (int w : {1, 2, 9, 16, 37})
        for (int h : {1, 7, 12})
            for (int width : {1, 2, 11, 16, 39, 65, 129})
                for (int height : {1, 5, 12, 17})
                    for (bool fit : {false, true})
                        for (bool mirror : {false, true})
                        {
                            Bitmap source(w, h);
                            CanvasRead251 tested(source, width, fit);
                            auto reference = [&](int x, int y) {
                                if (fit)
                                {
                                    x = x * w / width;
                                    y = y * h / height;
                                    if (mirror)
                                        x = w - 1 - x;
                                }
                                unsigned expected = 0;
                                if (x >= 0 && x < w && y >= 0 && y < h)
                                    expected = source.bytes[(h - 1 - y) * (w + 3) + x] * 0x1020305u;
                                return expected;
                            };
                            auto checkSpan = [&](int x, int y, int count) {
                                unsigned long buf[66] = {};
                                buf[0] = buf[count + 1] = 123;
                                tested.span(x, y, count, buf + 1, width, height, fit, mirror);
                                assert(buf[0] == 123 && buf[count + 1] == 123);
                                for (int i = 0; i < count; ++i)
                                {
                                    assert(buf[i + 1] == reference(x + i, y));
                                    ++checks;
                                }
                            };
                            auto check = [&](int x, int y) { checkSpan(x, y, 1); };
                            for (int y = 0; y < height; ++y)
                                for (int x = 0; x < width; x += 64)
                                    checkSpan(x, y, width - x > 64 ? 64 : width - x);
                            assert(tested.access.rows == unsigned(fit || height < h ? height : h));
                            for (int y = height + 1; y >= -height; --y)
                            {
                                checkSpan(-3, y, 64);
                                checkSpan(width - 2, y, 5);
                                for (int x = width + 2; x >= -width; --x)
                                    check(x, y);
                                for (int x = 2; x < width; ++x)
                                    check(x, y);
                                check(0, 0);
                                check(0, y);
                            }
                        }
    std::printf("%u pixel comparisons passed\n", checks);
}
