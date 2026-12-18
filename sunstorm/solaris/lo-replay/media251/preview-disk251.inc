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
struct PreviewRecord251 final : BitmapReplacement {
    std::shared_ptr<PreviewStore251> store;
    std::vector<unsigned> blocks;
    size_t bytes = 0;
    bool alpha = false;
    ~PreviewRecord251() {
        if (!store) return;
        std::lock_guard guard(store->lock);
        for (unsigned b : blocks) store->used.reset(b);
    }
    bool transfer(void* buffer, bool writing) const {
        auto* data = static_cast<char*>(buffer);
        size_t left = bytes;
        for (unsigned b : blocks) {
            if (lseek(store->fd,b*PreviewStore251::block,SEEK_SET)<0) return false;
            size_t n = std::min(left,PreviewStore251::block);
            while (n) {
                ssize_t done = writing ? ::write(store->fd,data,n) : ::read(store->fd,data,n);
                if (done<0 && errno==EINTR) continue;
                if (done<=0) return false;
                data += done;
                n -= done;
                left -= done;
            }
        }
        return left==0;
    }
};
struct DiskPreview251 final : BitmapCompressor {
    std::shared_ptr<PreviewStore251> store = std::make_shared<PreviewStore251>();
    std::shared_ptr<BitmapReplacement> Compress(const Bitmap& bitmap) const override {
        if (store->fd<0 || bitmap.IsEmpty()) return {};
        SvMemoryStream stream(49152,16384);
        // WriteDIBBitmapEx returns false for opaque images on this branch.
        const bool alpha = bitmap.HasAlpha();
        const bool ok = alpha ? WriteDIBBitmapEx(bitmap,stream)
                              : WriteDIB(bitmap,stream,false,true);
        if (!ok || stream.GetError()) return {};
        auto rec = std::make_shared<PreviewRecord251>();
        rec->store = store;
        rec->alpha = alpha;
        rec->bytes = stream.Tell();
        if (!rec->bytes || rec->bytes>PreviewStore251::block*PreviewStore251::count) return {};
        std::lock_guard guard(store->lock);
        for (unsigned b=0; rec->blocks.size()*PreviewStore251::block < rec->bytes; ++b) {
            if (b>=PreviewStore251::count) return {};
            if (!store->used.test(b)) {
                rec->blocks.push_back(b);
                store->used.set(b);
            }
        }
        if (!rec->transfer(const_cast<void*>(stream.GetData()),true)) return {};
        if (std::getenv("SST251_PREVIEW_TRACE"))
            std::fprintf(stderr,"disk251 write=%lu\n",static_cast<unsigned long>(rec->bytes));
        return rec;
    }
    Bitmap Decompress(const BitmapReplacement& replacement) const override {
        const auto& rec = static_cast<const PreviewRecord251&>(replacement);
        std::vector<char> data(rec.bytes);
        {
            std::lock_guard guard(store->lock);
            if (!rec.transfer(data.data(),false)) return {};
        }
        SvMemoryStream stream(data.data(),data.size(),StreamMode::READ);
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
std::shared_ptr<BitmapCompressor> diskCodec251()
{
    static std::mutex lock;
    static std::weak_ptr<DiskPreview251> weak;
    std::lock_guard guard(lock);
    auto codec = weak.lock();
    if (!codec) weak = codec = std::make_shared<DiskPreview251>();
    return codec;
}
}
