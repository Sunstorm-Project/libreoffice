// Host probe for the replay's zlib parameters. Build against its unpacked zlib.
#include <zlib.h>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

struct Allocations {
    size_t requested = 0;
    size_t live = 0;
    static void* allocate(void* opaque, unsigned count, unsigned size) {
        auto& a = *static_cast<Allocations*>(opaque);
        a.requested += size_t(count) * size;
        ++a.live;
        return std::calloc(count, size);
    }
    static void release(void* opaque, void* p) {
        auto& a = *static_cast<Allocations*>(opaque);
        if (p) --a.live;
        std::free(p);
    }
};

static size_t run(const std::string& data, int bits, int level, size_t chunk, int compression = 6) {
    Allocations a;
    z_stream z{};
    z.opaque = &a;
    z.zalloc = Allocations::allocate;
    z.zfree = Allocations::release;
    assert(deflateInit2(&z, compression, Z_DEFLATED, bits, level, Z_DEFAULT_STRATEGY) == Z_OK);
    std::vector<unsigned char> buf(chunk), result;
    for (size_t i=0; ; ) {
        size_t n = std::min(chunk, data.size()-i);
        z.next_in = reinterpret_cast<unsigned char*>(const_cast<char*>(data.data()+i));
        z.avail_in = n;
        int status;
        do {
            z.next_out = buf.data();
            z.avail_out = chunk;
            status = deflate(&z, n ? Z_NO_FLUSH : Z_FINISH);
            assert(status == Z_OK || status == Z_STREAM_END);
            result.insert(result.end(), buf.begin(), buf.end()-z.avail_out);
        } while (z.avail_in || (!n && status != Z_STREAM_END));
        if (!n) break;
        i += n;
    }
    assert(deflateEnd(&z) == Z_OK && !a.live);
    z_stream read{};
    assert(inflateInit2(&read, bits<0 ? -15 : 15) == Z_OK);
    std::string decoded(data.size()+1, 0);
    read.next_in = result.data();
    read.avail_in = result.size();
    read.next_out = reinterpret_cast<unsigned char*>(decoded.data());
    read.avail_out = decoded.size();
    assert(inflate(&read, Z_FINISH) == Z_STREAM_END && !read.avail_in);
    decoded.resize(read.total_out);
    assert(decoded == data);
    assert(inflateEnd(&read) == Z_OK);
    if (data.size()>1000000)
        std::printf("%zu bits=%d mem=%d allocation=%zu output=%zu\n",
                    data.size(), bits, level, a.requested, result.size());
    return a.requested;
}

int main() {
    std::puts(zlibVersion());
    std::string xml, noise;
    unsigned seed = 8;
    for (int i=0; i<30000; ++i)
        xml += "<text:p text:style-name=\"Standard\">line "+std::to_string(i)+"</text:p>";
    for (int i=0; i<1100000; ++i) {
        seed = 1664525u * seed + 1013904223u;
        noise.push_back(char(seed >> 24));
    }
    for (const auto& x : {std::string(), noise.substr(0,8191), noise.substr(0,8192),
                          noise.substr(0,8193), noise.substr(0,100001), xml, noise}) {
        auto backup = run(x,15,8,16384,Z_BEST_COMPRESSION);
        assert(run(x,15,5,16384,Z_BEST_COMPRESSION) < backup);
        auto zip = run(x,-15,8,32768);
        assert(run(x,-15,5,8192) < zip);
        auto png = run(x,15,8,8192);
        assert(run(x,13,5,8192) < png);
    }
}
