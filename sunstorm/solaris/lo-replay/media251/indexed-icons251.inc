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
    auto prefix=text.substr(0,split);
    auto stem=text.substr(split);
    const bool png=stem.ends_with(".png");
    if(png) stem.remove_suffix(4);
    if(stem.empty() || stem.size()>255) return {};
    if(prefix=="cmd/" && stem.size()>3 && (stem.starts_with("sc_") || stem.starts_with("lc_"))) {
        prefix=text.substr(0,split+3);
        stem.remove_prefix(3);
    }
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
            const auto bucket=code%g.count;
            const auto slot=g.payload+bucket;
            if(!(masks251[slot] & (1u<<((code>>24)&7)))) return {};
            const auto* p=names251+offsets251[g.first+bucket];
            const auto* end=names251+offsets251[g.first+bucket+1];
            unsigned offset=payloads251[slot];
            while(p<end) {
                const bool present=!g.bit || (*p++ & g.bit);
                const unsigned length=*p++;
                if(present) {
                    if(length==stem.size() && !std::memcmp(p,stem.data(),length)) {
                        const auto* payload=entries251+offset;
                        if(kind=='I')
                            return {reinterpret_cast<const char*>(payload),9};
                        const auto* target=aliases251+((unsigned(payload[0])<<8)|payload[1]);
                        return {reinterpret_cast<const char*>(target+1),target[0]};
                    }
                    offset+=kind=='I' ? 9 : 2;
                }
                p+=length;
            }
            break;
        }
    }
    return {};
}
// The packaged links contain no SVG aliases. Keep the complete key
// for the existing cache. Only successful resolutions populate it.
template<class Links> const OUString& indexedLink251(Links& links,const OUString& name) {
    auto find=[&](const OUString& key) -> const OUString* {
        auto i=links.find(key);
        if(i!=links.end()) return &i->second;
        auto target=lookup251('L',key);
        if(target.empty()) return nullptr;
        return &links.emplace(key,OUString::fromUtf8(target)).first->second;
    };
    if(auto* link=find(name.endsWith(".png") ? name : OUString(getNameNoExtension(name)+".png")))
        return *link;
    if constexpr(indexedSvgLinks251)
        if(auto* link=find(OUString(getNameNoExtension(name)+".svg")))
            return *link;
    return name;
}
// A clear bit rules out both images and aliases. A collision can only
// cause an extra exact probe. Keep unusual and non-ASCII paths intact.
bool possibleLocale251(std::u16string_view locale) {
    if(locale.empty()) return true;
    unsigned code=0;
    for(char16_t c : locale) {
        if(c>127 || c==u'/' || c==u'.') return true;
        code=(code*31+c)&255;
    }
    return localeBits251[code/8] & (1u<<(code%8));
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
        if(entry.size()!=9) throw container::NoSuchElementException();
        auto word=[&](unsigned off,unsigned count) {
            sal_uInt32 v=0;
            for(unsigned i=0;i<count;++i) v=(v<<8)|static_cast<unsigned char>(entry[off+i]);
            return v;
        };
        sal_uInt32 length=word(3,2);
        uno::Sequence<sal_Int8> bytes(length);
        sal_uInt64 got=0;
        std::lock_guard guard(lock);
        if(file.setPos(osl_Pos_Absolut,word(0,3))!=osl::File::E_None ||
           file.read(bytes.getArray(),length,got)!=osl::File::E_None || got!=length ||
           rtl_crc32(0,bytes.getConstArray(),length)!=word(5,4))
            throw container::NoSuchElementException();
        return bytes;
    }
    uno::Any SAL_CALL getByName(const OUString& name) override {
        auto bytes=readEntry(lookup251('I',name));
        return uno::Any(uno::Reference<io::XInputStream>(new comphelper::SequenceInputStream(bytes)));
    }
};
}
