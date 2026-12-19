#pragma once
#include <png.h>

// A private ABI between the paired SPARC core and provider. Keep each
// libpng object and all operations on it in the same library.
struct PngSink251 {
    void* stream;
    bool (*write)(void*, png_bytep, png_size_t);
};

#define PNG_CALLS251(F) \
    F(png_create_write_struct) F(png_create_info_struct) F(png_destroy_write_struct) \
    F(png_set_longjmp_fn) F(png_set_pHYs) F(png_set_bgr) F(png_set_compression_level) \
    F(png_set_compression_mem_level) F(png_set_compression_window_bits) \
    F(png_set_PLTE) F(png_set_IHDR) F(png_write_info) F(png_write_chunk) \
    F(png_get_channels) F(png_write_row) F(png_write_end)

struct PngApi251 {
#define FIELD251(fn) decltype(&::fn) fn;
    PNG_CALLS251(FIELD251)
#undef FIELD251
    void (*attach)(png_structp, PngSink251*);
};
using PngFactory251 = const PngApi251* (*)();
