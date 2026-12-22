# SPDX-License-Identifier: MPL-2.0
"""Avoid PATH_MAX temporaries for unescaped filenames in the private Unix SAL."""
from pathlib import Path
import sys


def adapt(source):
    def once(key, value):
        nonlocal source
        if source.count(key) != 1:
            raise ValueError('review SAL path converter '+key[:70])
        source = source.replace(key, value)

    for name in ('UnicodeToText', 'TextToUnicode'):
        member = '        rtl_'+name+'Converter m_converter;'
        # The two existing singletons independently capture the thread
        # encoding at construction. Never consult a later caller's locale.
        once(member, '''        rtl_TextEncoding const encoding = osl_getThreadTextEncoding();
'''+member)
        prefix = 'rtl_create'+name+'Converter ('
        once(prefix+'osl_getThreadTextEncoding())',prefix+'encoding)')
        method = '        static '+name+'Converter_Impl & getInstance()'
        once(method, '''        bool plain251() const {
            return encoding == RTL_TEXTENCODING_ASCII_US || encoding == RTL_TEXTENCODING_UTF8
                || encoding == RTL_TEXTENCODING_ISO_8859_1;
        }
'''+method)

    key = '    OUStringBuffer ubuf(static_cast<int>(text.size()));'
    once(key, '''    // Scheme, authority and encoded slash checks belong to the caller.
    // Leave percent sequences and non-ASCII input with the URI decoder.
    if (std::all_of(p, end, [](char16_t c) { return c > 0 && c < 128 && c != '%'; })
        && UnicodeToTextConverter_Impl::getInstance().plain251()) {
        OStringBuffer path(static_cast<sal_Int32>(text.size()));
        auto dest = path.appendUninitialized(static_cast<sal_Int32>(text.size()));
        for (auto c : text) *dest++ = static_cast<char>(c);
        *result = path.makeStringAndClear();
        return true;
    }
'''+key)
    key = '    for (sal_Size convert = pathname.getLength();;) {'
    once(key, '''    // Use the exact URI safe set, including slashes. Copy directly
    // into the final string only when neither conversion nor quoting
    // can change any byte.
    if (std::all_of(pathname.getStr(), pathname.getStr()+pathname.getLength(),
                    [](unsigned char c) { return c < uriCharClass.size() && uriCharClass[c]; })
        && TextToUnicodeConverter_Impl::getInstance().plain251()) {
        buf.appendAscii(pathname.getStr(), pathname.getLength());
        *url = buf.makeStringAndClear();
        return osl_File_E_None;
    }
'''+key)
    return source


if __name__ == '__main__':
    with Path('file_url.cxx').open('x') as out:
        out.write(adapt(Path(sys.argv[1]).read_text()))
