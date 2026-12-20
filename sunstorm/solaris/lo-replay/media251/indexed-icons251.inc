#include <comphelper/seqstream.hxx>
#include <com/sun/star/container/NoSuchElementException.hpp>
#include <rtl/crc.h>
#include <cstring>
#include <cstdlib>
#include <cstdio>
namespace {
#include "icon-index251.hxx"
std::string_view lookup251(char kind, const OUString& path) {
    OString key=OUStringToOString(path,RTL_TEXTENCODING_UTF8);
    std::string_view text(key.getStr(),key.getLength());
    const auto split=text.rfind('/')+1;
    const auto prefix=text.substr(0,split);
    auto stem=text.substr(split);
    const bool png=stem.ends_with(".png");
    if(png) stem.remove_suffix(4);
    if(stem.empty() || stem.size()>255) return {};
    unsigned lo=0, hi=sizeof(groups251)/sizeof(groups251[0]);
    while(lo<hi) {
        const unsigned mid=lo+(hi-lo)/2;
        const auto& g=groups251[mid];
        int cmp=kind-g.kind;
        if(!cmp) cmp=int(png)-g.png;
        if(!cmp) cmp=prefix.compare(std::string_view(
            reinterpret_cast<const char*>(dirs251+g.pos),g.len));
        if(cmp<0) hi=mid;
        else if(cmp>0) lo=mid+1;
        else {
            const auto code=rtl_crc32(0,stem.data(),stem.size());
            const auto slot=g.first+code%g.count;
            if(!(masks251[slot] & (1u<<((code>>24)&7)))) return {};
            const auto* p=entries251+offsets251[slot];
            while(p<entries251+offsets251[slot+1]) {
                if(p[0]==stem.size() && !std::memcmp(p+2,stem.data(),stem.size()))
                    return {reinterpret_cast<const char*>(p+2+p[0]),p[1]};
                p+=2+p[0]+p[1];
            }
            break;
        }
    }
    return {};
}
class IndexedIcons251 final : public cppu::WeakImplHelper<container::XNameAccess> {
    osl::File file;
    std::mutex lock;
public:
    explicit IndexedIcons251(const OUString& url):file(url){}
    bool ready() {
        sal_uInt64 size=0;
        return file.open(osl_File_OpenFlag_Read)==osl::File::E_None &&
            file.getSize(size)==osl::File::E_None && size==archiveSize251;
    }
    uno::Type SAL_CALL getElementType() override { return cppu::UnoType<io::XInputStream>::get(); }
    sal_Bool SAL_CALL hasElements() override {return true;}
    uno::Sequence<OUString> SAL_CALL getElementNames() override {return {};}
    sal_Bool SAL_CALL hasByName(const OUString& name) override {
        return !lookup251('I',name).empty();
    }
    uno::Sequence<sal_Int8> readEntry(std::string_view entry) {
        if(entry.size()!=12) throw container::NoSuchElementException();
        auto word=[&](unsigned off) {
            sal_uInt32 v=0;
            for(unsigned i=0;i<4;++i) v=(v<<8)|static_cast<unsigned char>(entry[off+i]);
            return v;
        };
        sal_uInt32 length=word(4);
        uno::Sequence<sal_Int8> bytes(length);
        sal_uInt64 got=0;
        std::lock_guard guard(lock);
        if(file.setPos(osl_Pos_Absolut,word(0))!=osl::File::E_None ||
           file.read(bytes.getArray(),length,got)!=osl::File::E_None || got!=length ||
           rtl_crc32(0,bytes.getConstArray(),length)!=word(8))
            throw container::NoSuchElementException();
        return bytes;
    }
    uno::Any SAL_CALL getByName(const OUString& name) override {
        auto bytes=readEntry(lookup251('I',name));
        return uno::Any(uno::Reference<io::XInputStream>(new comphelper::SequenceInputStream(bytes)));
    }
};
}
