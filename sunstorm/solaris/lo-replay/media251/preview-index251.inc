// Private storage for the live window of page thumbnails. Write the original
// colors and their indices directly. Never quantize or reinterpret alpha.
namespace {
class PreviewAccess251 {
    SalBitmap* impl;
    BitmapAccessMode mode;
public:
    BitmapBuffer* const data;
    PreviewAccess251(const Bitmap& bitmap, BitmapAccessMode access)
        : impl(bitmap.ImplGetSalBitmap().get()), mode(access),
          data(impl ? impl->AcquireBuffer(access) : nullptr) {}
    PreviewAccess251(const PreviewAccess251&) = delete;
    ~PreviewAccess251() { if (data) impl->ReleaseBuffer(data,mode); }
};

// Preserve all four native bytes, including the unused byte in XRGB. Use
// byte copies so neither aliasing nor alignment depends on the allocator.
struct PreviewMeta251 {
    Size size;
    MapMode map;
    Size pref;
    ScanlineFormat format;
    unsigned count = 0;
    unsigned payload = 0; // Full pixel count means one literal index per pixel.

    explicit PreviewMeta251(const Bitmap& bitmap)
        : size(bitmap.GetSizePixel()), map(bitmap.GetPrefMapMode()),
          pref(bitmap.GetPrefSize()), format(ScanlineFormat::NONE) {}

};

struct PreviewIndex251 : PreviewMeta251 {
    std::unique_ptr<sal_uInt8[]> pixels;
    std::unique_ptr<sal_uInt32[]> colors;
    // Bound both scratch space and work spent on busy pictures. A pair
    // stores (length minus one, color index), even across row boundaries.
    static constexpr unsigned runLimit = 1024;
    using PreviewMeta251::PreviewMeta251;
    explicit PreviewIndex251(const PreviewMeta251& info) : PreviewMeta251(info) {}

    // The unlinked file belongs to this process. Dimensions, pixel format
    // and preferred map mode stay with the record. Only the palette and
    // indices go to disk. Never persist object pointers or unused colors.
    std::shared_ptr<PreviewRecord251> save(const std::shared_ptr<PreviewStore251>& store) const {
        if (store->fd < 0) return {};
        auto rec = std::make_shared<PreviewRecord251>();
        rec->store = store;
        const size_t palette = count * sizeof(colors[0]);
        if (!rec->writeAt(0,colors.get(),palette)
            || !rec->writeAt(palette,pixels.get(),payload))
            return {};
        rec->indexed = std::make_shared<PreviewMeta251>(*this);
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 write=%lu\n",static_cast<unsigned long>(rec->bytes));
        return rec;
    }

    static std::shared_ptr<PreviewIndex251> load(const PreviewRecord251& rec) {
        const auto& meta = *rec.indexed;
        if (!meta.count || meta.count > 256 || meta.size.Width() <= 0
            || meta.size.Height() <= 0 || meta.size.Width() > 262144 / meta.size.Height())
            return {};
        const size_t n = meta.size.Width()*meta.size.Height();
        const size_t palette = meta.count * sizeof(sal_uInt32);
        const unsigned bytes = meta.payload;
        if (n <= runLimit || !bytes || rec.bytes != palette+bytes
            || (bytes != n && (bytes > runLimit || bytes % 2))) return {};
        auto index = std::make_shared<PreviewIndex251>(meta);
        index->colors.reset(new sal_uInt32[meta.count]);
        index->pixels.reset(new sal_uInt8[bytes]);
        if (!rec.readAt(0,index->colors.get(),palette)
            || !rec.readAt(palette,index->pixels.get(),bytes))
            return {};
        // Validate once before sharing this immutable index with any painter.
        size_t decoded = 0;
        for (unsigned i=0; i<bytes; ++i) {
            if (bytes != n) decoded += 1u + index->pixels[i++];
            else ++decoded;
            if (index->pixels[i] >= meta.count) return {};
        }
        if (decoded != n) return {};
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 read=%lu\n",static_cast<unsigned long>(rec.bytes));
        return index;
    }

    sal_Int32 bytes() const { return sizeof(*this) + count*sizeof(colors[0]) + payload; }

    bool matches(const BitmapBuffer* b) const {
        return b && b->mpBits && b->mnBitCount == 32
            && b->mnWidth == size.Width() && b->mnHeight == size.Height()
            && b->meDirection == ScanlineDirection::TopDown
            && b->mnScanlineSize == 4u * size.Width()
            && (b->meFormat == ScanlineFormat::N32BitTcArgb
                || b->meFormat == ScanlineFormat::N32BitTcXrgb);
    }

    bool index(const Bitmap& bitmap) {
        if (size.Width() <= 0 || size.Height() <= 0
            || size.Width() > 262144 / size.Height()) return false;
        const size_t n = size.Width()*size.Height();
        if (n <= runLimit) return false;
        PreviewAccess251 access(bitmap, BitmapAccessMode::Read);
        if (!matches(access.data)) return false;
        format = access.data->meFormat;
        sal_uInt32 palette[256];
        sal_uInt8 runs[runLimit];
        // At most half full. Repeated pixels skip the lookup entirely.
        sal_uInt16 slots[512] = {};
        unsigned last = 0;
        for (size_t i=0; i<n; ++i) {
            sal_uInt32 word;
            std::memcpy(&word, access.data->mpBits+4*i, 4);
            if (!count || word != palette[last]) {
                unsigned hash = ((word ^ (word >> 16)) * 2654435761u) >> 23;
                while (slots[hash] && palette[slots[hash]-1] != word)
                    hash = (hash+1) & 511;
                if (!slots[hash]) {
                    if (count == 256) return false;
                    palette[count] = word;
                    slots[hash] = ++count;
                }
                last = slots[hash]-1;
            }
            if (!pixels) {
                if (payload && runs[payload-1] == last && runs[payload-2] < 255) {
                    ++runs[payload-2];
                    continue;
                }
                if (payload < runLimit) {
                    runs[payload++] = 0;
                    runs[payload++] = static_cast<sal_uInt8>(last);
                    continue;
                }
                // Switch once to literal indices without rescanning the image.
                pixels.reset(new sal_uInt8[n]);
                auto* out = pixels.get();
                for (unsigned j=0; j<payload; j+=2) {
                    unsigned length = 1u + runs[j];
                    std::memset(out, runs[j+1], length);
                    out += length;
                }
                payload = n;
            }
            pixels[i] = static_cast<sal_uInt8>(last);
        }
        colors.reset(new sal_uInt32[count]);
        std::memcpy(colors.get(), palette, count*sizeof(palette[0]));
        if (!pixels) {
            pixels.reset(new sal_uInt8[payload]);
            std::memcpy(pixels.get(), runs, payload);
        }
        return true;
    }

    Bitmap expand() const {
        Bitmap result(size, vcl::PixelFormat::N32_BPP);
        {
            PreviewAccess251 access(result, BitmapAccessMode::Write);
            if (!matches(access.data)) return {};
            access.data->meFormat = format;
            const size_t n = size.Width()*size.Height();
            auto* out = access.data->mpBits;
            for (unsigned i=0; i<payload; ++i) {
                unsigned length = payload == n ? 1u : 1u + pixels[i++];
                const sal_uInt32 word = colors[pixels[i]];
                do {
                    std::memcpy(out, &word, 4);
                    out += 4;
                } while (--length);
            }
        }
        result.SetPrefMapMode(map);
        result.SetPrefSize(pref);
        return result;
    }
};
}
