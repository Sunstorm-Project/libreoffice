#pragma once
#include <com/sun/star/uno/RuntimeException.hpp>
#include <cstdio>
namespace weld {
[[noreturn]] static void fail251(const OUString& file,const OUString& id,const char* method) {
    const OUString reason=u"Unsupported Motif operation "_ustr+OUString::createFromAscii(method)
        +u" in "_ustr+(file.isEmpty()?u"<direct>"_ustr:file)+u" widget "_ustr+id;
    std::fprintf(stderr,"weld251 %s\n",OUStringToOString(reason,RTL_TEXTENCODING_UTF8).getStr());
    throw css::uno::RuntimeException(reason);
}
}
