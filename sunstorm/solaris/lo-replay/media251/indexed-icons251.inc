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
    unsigned slot=rtl_crc32(rtl_crc32(0,&kind,1),key.getStr(),key.getLength())%512;
    const unsigned char* p=entries251+offsets251[slot];
    while(p<entries251+offsets251[slot+1]) {
        if(p[2]==kind && p[0]==key.getLength()+1 &&
           !std::memcmp(p+3,key.getStr(),key.getLength()))
            return {reinterpret_cast<const char*>(p+2+p[0]),p[1]};
        p+=2+p[0]+p[1];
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
