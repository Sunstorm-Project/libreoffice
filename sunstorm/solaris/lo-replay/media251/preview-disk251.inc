// Included in SlsBitmapCache.cxx inside sd::slidesorter::cache.
// Each live record owns blocks in a private unlinked file. Recycled cache
// entries share records, so replacing one entry cannot corrupt another.
// Solaris 2.5.1 predates the large-file mkstemp64 redirect.
// This store is capped at 64 MiB. Bind the original libc entry point.
extern "C" int previewTemp251(char*) asm("mkstemp");
namespace {
bool disk251()
{
    const char* mode = std::getenv("SST251_PREVIEW_DISK");
    return mode && mode[0]=='1' && !mode[1];
}
struct PreviewStore251 {
    std::mutex lock;
    int fd = -1;
    static constexpr size_t block = 16384;
    static constexpr size_t count = 4096;
    std::bitset<count> used;
    size_t next = 0;
    PreviewStore251() {
        char name[] = "/var/tmp/lo-preview-XXXXXX";
        fd = previewTemp251(name);
        if (fd >= 0 && (unlink(name) || fcntl(fd,F_SETFD,FD_CLOEXEC)<0)) {
            close(fd);
            fd = -1;
        }
    }
    ~PreviewStore251() { if (fd>=0) close(fd); }
};
struct PreviewMeta251;
struct PreviewRecord251 final : BitmapReplacement {
    std::shared_ptr<PreviewStore251> store;
    std::vector<unsigned> blocks;
    size_t bytes = 0;
    bool alpha = false;
    std::shared_ptr<const PreviewMeta251> indexed;
    ~PreviewRecord251() {
        if (!store) return;
        std::lock_guard guard(store->lock);
        for (unsigned b : blocks) store->used.reset(b);
    }
    static constexpr size_t block = PreviewStore251::block;
    static constexpr size_t limit = block * PreviewStore251::count;

    // Callers own the record throughout the operation. Serialize the shared
    // descriptor's seek and transfer, never the bitmap encoder or decoder.
    bool transfer(size_t pos, void* dst, const void* src, size_t size) const {
        while (size) {
            const size_t offset = pos % block;
            const size_t physical = blocks[pos / block] * block + offset;
            if (lseek(store->fd, physical, SEEK_SET) < 0) return false;
            const size_t chunk = std::min(size, block - offset);
            size_t done = 0;
            while (done < chunk) {
                ssize_t n = src ? ::write(store->fd, static_cast<const char*>(src) + done, chunk - done)
                                : ::read(store->fd, static_cast<char*>(dst) + done, chunk - done);
                if (n < 0 && errno == EINTR) continue;
                if (n <= 0) return false;
                done += n;
            }
            if (src) src = static_cast<const char*>(src) + chunk;
            else dst = static_cast<char*>(dst) + chunk;
            pos += chunk;
            size -= chunk;
        }
        return true;
    }
    bool readAt(size_t pos, void* dst, size_t size) const {
        if (pos > bytes || size > bytes - pos) return false;
        std::lock_guard guard(store->lock);
        return transfer(pos, dst, nullptr, size);
    }
    bool writeAt(size_t pos, const void* src, size_t size) {
        if (pos > limit || size > limit - pos) return false;
        std::lock_guard guard(store->lock);
        while (blocks.size() * block < pos + size) {
            if (store->used.all()) return false;
            while (store->used.test(store->next))
                store->next = (store->next + 1) % PreviewStore251::count;
            blocks.push_back(store->next);
            store->used.set(store->next);
            store->next = (store->next + 1) % PreviewStore251::count;
        }
        // DIB reserves the image size and patches it after writing pixels.
        // A recycled block must never expose bytes from another preview.
        static constexpr char zeros[128] = {};
        while (bytes < pos) {
            size_t n = std::min(pos - bytes, sizeof zeros);
            if (!transfer(bytes, nullptr, zeros, n)) return false;
            bytes += n;
        }
        if (!transfer(pos, nullptr, src, size)) return false;
        bytes = std::max(bytes, pos + size);
        return true;
    }
};

class PreviewStream251 final : public SvStream {
    const PreviewRecord251& record;
    PreviewRecord251* writer = nullptr;
    size_t pos = 0;
public:
    explicit PreviewStream251(const PreviewRecord251& r) : record(r) {
        m_isWritable = false;
        m_eStreamMode = StreamMode::READ;
        SetBufferSize(4096);
    }
    explicit PreviewStream251(PreviewRecord251& r)
        : PreviewStream251(static_cast<const PreviewRecord251&>(r)) {
        writer = &r;
        m_isWritable = true;
        m_eStreamMode = StreamMode::READWRITE;
    }
    sal_uInt64 TellEnd() override {
        FlushBuffer();
        return record.bytes;
    }
protected:
    sal_uInt64 SeekPos(sal_uInt64 n) override {
        if (n == STREAM_SEEK_TO_END) n = record.bytes;
        if (n > PreviewRecord251::limit || (!writer && n > record.bytes))
            SetError(SVSTREAM_SEEK_ERROR);
        else pos = static_cast<size_t>(n);
        return pos;
    }
    size_t GetData(void* data, size_t n) override {
        if (GetError() || pos >= record.bytes) return 0;
        n = std::min(n, record.bytes - pos);
        if (!record.readAt(pos, data, n)) {
            SetError(SVSTREAM_READ_ERROR);
            return 0;
        }
        pos += n;
        return n;
    }
    size_t PutData(const void* data, size_t n) override {
        if (GetError() || !writer || !writer->writeAt(pos, data, n)) {
            SetError(SVSTREAM_WRITE_ERROR);
            return 0;
        }
        pos += n;
        return n;
    }
    void FlushData() override {}
    void SetSize(sal_uInt64) override { SetError(SVSTREAM_WRITE_ERROR); }
};

struct DiskPreview251 final : BitmapCompressor {
    std::shared_ptr<PreviewStore251> store = std::make_shared<PreviewStore251>();
    std::shared_ptr<BitmapReplacement> Compress(const Bitmap& bitmap) const override {
        if (store->fd<0 || bitmap.IsEmpty()) return {};
        auto rec = std::make_shared<PreviewRecord251>();
        rec->store = store;
        rec->alpha = bitmap.HasAlpha();
        PreviewStream251 stream(*rec);
        const bool ok = rec->alpha ? WriteDIBBitmapEx(bitmap, stream)
                                   : WriteDIB(bitmap, stream, false, true);
        stream.Flush();
        if (!ok || stream.GetError() || !rec->bytes) return {};
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 write=%lu\n",static_cast<unsigned long>(rec->bytes));
        return rec;
    }
    Bitmap Decompress(const BitmapReplacement& replacement) const override {
        const auto& rec = static_cast<const PreviewRecord251&>(replacement);
        if (rec.indexed) return {}; // Only CacheEntry can restore native indices.
        PreviewStream251 stream(rec);
        Bitmap result;
        const bool ok = rec.alpha ? ReadDIBBitmapEx(result,stream)
                                  : ReadDIB(result,stream,true);
        if (!ok || stream.GetError()) return {};
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 read=%lu\n",static_cast<unsigned long>(rec.bytes));
        return result;
    }
    bool IsLossless() const override { return true; }
};
std::shared_ptr<DiskPreview251> diskCodec251()
{
    static std::mutex lock;
    static std::weak_ptr<DiskPreview251> weak;
    std::lock_guard guard(lock);
    auto codec = weak.lock();
    if (!codec) weak = codec = std::make_shared<DiskPreview251>();
    return codec;
}
}
