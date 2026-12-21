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

    explicit PreviewMeta251(const Bitmap& bitmap)
        : size(bitmap.GetSizePixel()), map(bitmap.GetPrefMapMode()),
          pref(bitmap.GetPrefSize()), format(ScanlineFormat::NONE) {}

};

struct PreviewIndex251 : PreviewMeta251 {
    std::unique_ptr<sal_uInt8[]> pixels;
    sal_uInt32 colors[256];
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
        if (!rec->writeAt(0,colors,palette)
            || !rec->writeAt(palette,pixels.get(),size.Width()*size.Height()))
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
        if (rec.bytes != palette+n) return {};
        auto index = std::make_shared<PreviewIndex251>(meta);
        index->pixels.reset(new sal_uInt8[n]);
        if (!rec.readAt(0,index->colors,palette)
            || !rec.readAt(palette,index->pixels.get(),n))
            return {};
        for (size_t i=0; i<n; ++i)
            if (index->pixels[i] >= meta.count) return {};
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 read=%lu\n",static_cast<unsigned long>(rec.bytes));
        return index;
    }

    sal_Int32 bytes() const { return sizeof(*this) + size.Width()*size.Height(); }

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
        if (n <= 1024) return false;
        PreviewAccess251 access(bitmap, BitmapAccessMode::Read);
        if (!matches(access.data)) return false;
        format = access.data->meFormat;
        pixels.reset(new sal_uInt8[n]);
        // At most half full. Repeated pixels skip the lookup entirely.
        sal_uInt16 slots[512] = {};
        unsigned last = 0;
        for (size_t i=0; i<n; ++i) {
            sal_uInt32 word;
            std::memcpy(&word, access.data->mpBits+4*i, 4);
            if (!count || word != colors[last]) {
                unsigned hash = ((word ^ (word >> 16)) * 2654435761u) >> 23;
                while (slots[hash] && colors[slots[hash]-1] != word)
                    hash = (hash+1) & 511;
                if (!slots[hash]) {
                    if (count == 256) return false;
                    colors[count] = word;
                    slots[hash] = ++count;
                }
                last = slots[hash]-1;
            }
            pixels[i] = static_cast<sal_uInt8>(last);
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
            for (size_t i=0; i<n; ++i)
                std::memcpy(access.data->mpBits+4*i, &colors[pixels[i]], 4);
        }
        result.SetPrefMapMode(map);
        result.SetPrefSize(pref);
        return result;
    }
};
}
