// SPDX-License-Identifier: MPL-2.0
// Link with the native SAL object list so both private path functions run.
#include "file_url.hxx"
#include <osl/thread.h>
#include <rtl/string.hxx>
#include <rtl/ustring.hxx>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <string>

namespace {
using rtl::OString;
using rtl::OUString;

template<class String> void emit(oslFileError code, String const& text) {
    sal_Int32 n = text.getLength();
    assert(!text.getStr()[n]);
    std::fwrite(&code,sizeof code,1,stdout);
    std::fwrite(&n,sizeof n,1,stdout);
    std::fwrite(text.getStr(),sizeof(*text.getStr()),n,stdout);
}
void decode(OUString const& url) {
    OString result = "initial"_ostr;
    auto status = osl::detail::convertUrlToPathname(url,&result);
    emit(status,result);
}
void path(OString const& value) {
    OUString url = u"initial"_ustr;
    auto status = osl::detail::convertPathnameToUrl(value,&url);
    emit(status,url);
    if (status == osl_File_E_None) decode(url);
}
}

int main(int argc, char** argv) {
    assert(argc == 2);
    constexpr rtl_TextEncoding modes[] = { RTL_TEXTENCODING_UTF8, RTL_TEXTENCODING_ASCII_US,
        RTL_TEXTENCODING_ISO_8859_1, RTL_TEXTENCODING_MS_1252, RTL_TEXTENCODING_SHIFT_JIS };
    auto mode = std::atoi(argv[1]);
    assert(mode >= 0 && mode < 5);
    osl_setThreadTextEncoding(modes[mode]);
    path("/opt/sst/libreoffice/share/registry/main.xcd"_ostr);
    for (auto name : { u""_ustr, u"file:"_ustr, u"relative/name"_ustr, u"/abs"_ustr,
                       u"file://localhost/path"_ustr, u"file:///path%20a"_ustr, u"file:///a%2Fb"_ustr,
                       u"file:///a%2fb"_ustr, u"file:///bad%"_ustr, u"file:///a%0X"_ustr,
                       u"file:///a%00b"_ustr, u"file:///a%FF"_ustr, u"file:///\u00c9"_ustr,
                       u"file:///\U0001F600"_ustr, u"file:////a//b/"_ustr, u"file:///a b#c?"_ustr })
        decode(name);
    for (int c=0; c<256; ++c) {
        const char bytes[] = { '/',char(c),'x' };
        path(OString(bytes,3));
        const sal_Unicode data[] = { 'f','i','l','e',':','/','/','/',sal_Unicode(c),'x' };
        decode(OUString(data,10));
    }
    for (auto n : {0,1,9,15,16,47,48,63,127,128,255,256,1023,1024,1025,4095,4096,4097,8193}) {
        std::string s(n,'t');
        if (n) s[0]='/';
        path(OString(s.data(),n));
        if (n>2) {
            s[n-2]='%';
            path(OString(s.data(),n));
        }
    }
    std::mt19937 random(251);
    for (int i=0; i!=2048; ++i) {
        if (i==1024) osl_setThreadTextEncoding(modes[(mode+1)%5]);
        std::string s("/");
        auto length = random()%131;
        for (unsigned j=0; j<length; ++j)
            s += char(1+random()%(i%2 ? 127 : 255));
        path(OString(s.data(),sal_Int32(s.size())));
    }
    assert(!std::ferror(stdout));
}
