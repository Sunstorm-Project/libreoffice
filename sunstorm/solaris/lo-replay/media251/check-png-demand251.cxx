// Linux host check. Use the replay provider and an independent system reader.
#include "png-api251.hxx"
#include <cassert>
#include <cstring>
#include <dlfcn.h>
#include <vector>

static bool append(void* p, png_bytep data, png_size_t n) {
    if (!p) return false;
    auto& bytes = *static_cast<std::vector<unsigned char>*>(p);
    bytes.insert(bytes.end(),data,data+n);
    return true;
}

static unsigned char pixels[] = {19,27,32,255, 200,51,63,120};
static bool encode(const PngApi251& api, PngSink251& sink) {
    auto p = api.png_create_write_struct(PNG_LIBPNG_VER_STRING,nullptr,nullptr,nullptr);
    assert(p);
    auto info = api.png_create_info_struct(p);
    assert(info);
    auto* jump = api.png_set_longjmp_fn(p,longjmp,sizeof(jmp_buf));
    assert(jump);
    if (setjmp(*jump)) {
        api.png_destroy_write_struct(&p,&info);
        return false;
    }
    api.attach(p,&sink);
    api.png_set_compression_level(p,6);
    api.png_set_compression_mem_level(p,5);
    api.png_set_compression_window_bits(p,13);
    api.png_set_IHDR(p,info,2,1,8,PNG_COLOR_TYPE_RGBA,0,0,0);
    api.png_write_info(p,info);
    api.png_write_row(p,pixels);
    api.png_write_end(p,info);
    api.png_destroy_write_struct(&p,&info);
    return true;
}

int main() {
    const char* file="./libsstpngwrite.so";
    assert(!dlopen("./missing-provider.so",RTLD_NOW));
    for (int trial=0; trial<4; ++trial) {
        assert(!dlopen(file,RTLD_NOLOAD|RTLD_NOW));
        void* mod=dlopen(file,RTLD_NOW|RTLD_LOCAL);
        assert(mod && !dlsym(mod,"sunstorm_png_write_v2"));
        auto factory=reinterpret_cast<PngFactory251>(dlsym(mod,"sunstorm_png_write_v1"));
        assert(factory);
        std::vector<unsigned char> bytes;
        PngSink251 sink{trial==1 ? nullptr : &bytes,append};
        assert(encode(*factory(),sink)==(trial!=1));
        assert(!dlclose(mod));
        assert(!dlopen(file,RTLD_NOLOAD|RTLD_NOW));
        if (trial==1) continue;
        png_image image{};
        image.version=PNG_IMAGE_VERSION;
        assert(png_image_begin_read_from_memory(&image,bytes.data(),bytes.size()));
        assert(image.width==2 && image.height==1);
        image.format=PNG_FORMAT_RGBA;
        unsigned char out[sizeof pixels];
        assert(png_image_finish_read(&image,nullptr,out,0,nullptr));
        assert(!std::memcmp(out,pixels,sizeof pixels));
        png_image_free(&image);
    }
}
