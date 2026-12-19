#include "png-api251.hxx"

namespace {
void emit251(png_structp png, png_bytep data, png_size_t size) {
    auto* sink = static_cast<PngSink251*>(png_get_io_ptr(png));
    if (!sink || !sink->write(sink->stream, data, size))
        png_error(png, "Write Error");
}
void attach251(png_structp png, PngSink251* sink) {
    png_set_write_fn(png, sink, emit251, nullptr);
}
#define ADDRESS251(fn) &fn,
const PngApi251 api = { PNG_CALLS251(ADDRESS251) &attach251 };
#undef ADDRESS251
}

extern "C" __attribute__((visibility("default")))
const PngApi251* sunstorm_png_write_v1() { return &api; }
