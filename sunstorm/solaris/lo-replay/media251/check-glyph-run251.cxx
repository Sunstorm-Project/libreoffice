// Host test. Build with C++17 and pkg-config --cflags --libs cairo fontconfig.
#include <cairo.h>
#include "glyph-run251.hxx"
#include <cassert>
#include <fontconfig/fontconfig.h>
#include <cstdlib>
#include <new>
#include <iostream>
#include <vector>

static std::size_t arrays;
void* operator new[](std::size_t n)
{
    ++arrays;
    if (auto p = std::malloc(n ? n : 1))
        return p;
    throw std::bad_alloc();
}
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { std::free(p); }

static cairo_glyph_t glyph(std::size_t i)
{
    return {static_cast<unsigned long>(1 + i % 85),
            double(i % 32) * 13.25 + 2.5, double(i / 32) * 17.5 + 18};
}

static void draw(cairo_t* cr, const cairo_glyph_t* g, std::size_t size, bool rotated)
{
    cairo_matrix_t matrix;
    cairo_matrix_init_scale(&matrix, 13, 13);
    if (rotated)
        cairo_matrix_rotate(&matrix, 1.5707963267948966);
    cairo_set_font_matrix(cr, &matrix);
    cairo_show_glyphs(cr, g, static_cast<int>(size));
    assert(cairo_status(cr) == CAIRO_STATUS_SUCCESS);
}

static std::vector<unsigned char> render(const std::vector<cairo_glyph_t>& glyphs,
                                         const std::vector<int>& flags, GlyphRun251* run)
{
    constexpr int width = 448, height = 340;
    std::vector<unsigned char> pixels(width * height);
    auto* surface = cairo_image_surface_create_for_data(pixels.data(), CAIRO_FORMAT_A8,
                                                       width, height, width);
    auto* cr = cairo_create(surface);
    cairo_set_antialias(cr, CAIRO_ANTIALIAS_NONE);
    for (std::size_t i = 0; i < flags.size();)
    {
        auto next = flags[i] ? i + 1 :
            std::size_t(std::find(flags.begin()+i+1, flags.end(), 1) - flags.begin());
        if (run)
        {
            assert(run->endOfRun(i) == next);
            draw(cr, &(*run)[i], next-i, run->vertical(i));
        }
        else
            draw(cr, glyphs.data()+i, next-i, flags[i]);
        i = next;
    }
    cairo_destroy(cr);
    cairo_surface_flush(surface);
    cairo_surface_destroy(surface);
    if (glyphs.size() > 4)
        assert(std::any_of(pixels.begin(), pixels.end(), [](auto x){ return x != 0; }));
    return pixels;
}

static void test(std::size_t n, std::size_t total, unsigned mask, bool raster)
{
    auto before = arrays;
    GlyphRun251 run;
    std::vector<cairo_glyph_t> old;
    std::vector<int> flags;
    for (std::size_t i = 0; i < n; ++i)
    {
        bool vertical = mask == 65536 ? i == n-1 : ((mask >> (i % 16)) & 1);
        auto g = glyph(i);
        old.push_back(g);
        flags.push_back(vertical);
        run.append(g, vertical, total);
    }
    if (n <= 16)
        assert(arrays == before);
    if (n > 16 && n <= 64 && mask == 0)
        assert(arrays == before + 1);
    assert(run.size() == n);
    for (std::size_t i = 0; i < n; ++i)
    {
        assert(run[i].index == old[i].index && run[i].x == old[i].x && run[i].y == old[i].y);
        assert(run.vertical(i) == bool(flags[i]));
    }
    for (std::size_t i = 0; i < n;)
    {
        auto next = i+1;
        if (!flags[i])
            while (next < n && !flags[next]) ++next;
        assert(run.endOfRun(i) == next);
        i = next;
    }
    if (raster)
        assert(render(old, flags, nullptr) == render(old, flags, &run));
}

int main()
{
    for (unsigned mask = 0; mask < 65536; ++mask)
        test(16, 16, mask, false);
    int pairs = 0;
    for (unsigned n : {0,1,2,15,16,17,18,31,32,33,63,64,65,127,128,129,255,256,257,512,4097})
        for (unsigned mask : {0,1,0x8000,0xAAAA,0xFFFF,65536})
            for (auto total : {n, 1000000u})
            {
                test(n, total, mask, n <= 512);
                pairs += n <= 512;
            }
    std::cout << "65536 masks, 252 length and selection tests, " << pairs << " Cairo pairs\n";
    cairo_debug_reset_static_data();
    FcFini();
}
