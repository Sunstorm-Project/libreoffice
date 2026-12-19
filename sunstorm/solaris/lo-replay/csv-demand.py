"""Keep Calc's bundled Orcus parser out of the startup dependency graph."""
from pathlib import Path
import sys

fetch = 'sc/source/ui/dataprovider/csvdataprovider.cxx'
stream = 'sc/source/ui/docshell/datastream.cxx'
dialog = 'sc/source/ui/miscdlgs/dataproviderdlg.cxx'
header = 'sc/source/ui/inc/dataprovider.hxx'
tarball = 'external/liborcus/UnpackedTarball_liborcus.mk'
library = 'sc/Library_sc.mk'

provider = r'''
#include "orcus/csv_parser.hpp"
#include <exception>

namespace {
struct CsvSink251 {
    void* context;
    void (*send)(void*, const char*, std::size_t, bool);
    void (*finish)(void*);
    void begin_parse() {}
    void end_parse() {}
    void begin_row() {}
    void end_row() { finish(context); }
    void cell(std::string_view text, bool transient) {
        send(context, text.data(), text.size(), transient);
    }
};
}

extern "C" __attribute__((visibility("default"))) void sunstorm_csv_v1(
    const char* data, std::size_t length, void* context,
    void (*cell)(void*, const char*, std::size_t, bool), void (*row)(void*),
    std::exception_ptr* error)
{
    static const auto config = [] {
        orcus::csv::parser_config value;
        value.delimiters.push_back(',');
        value.text_qualifier = '"';
        return value;
    }();
    CsvSink251 sink{context, cell, row};
    orcus::csv_parser<CsvSink251> parser({data, length}, sink, config);
    try {
        parser.parse();
    } catch (const orcus::parse_error&) {
        if (!error)
            throw;
        *error = std::current_exception();
    }
}
'''

client = r'''
#pragma once
#include <com/sun/star/uno/RuntimeException.hpp>
#include <osl/module.hxx>
#include <exception>
#include <string_view>

namespace sc::csv251 {
using Parse = void (*)(const char*, std::size_t, void*,
                       void (*)(void*, const char*, std::size_t, bool),
                       void (*)(void*), std::exception_ptr*);
inline void anchor() {}
inline Parse acquire() {
    struct Provider {
        osl::Module module;
        Parse parse;
        Provider() {
            if (!module.loadRelative(anchor, "liborcus-parser-0.21.so.0", SAL_LOADMODULE_NOW)
                || !(parse = reinterpret_cast<Parse>(module.getFunctionSymbol("sunstorm_csv_v1"))))
                throw css::uno::RuntimeException(u"CSV parser unavailable"_ustr);
        }
    };
    static Provider provider;
    return provider.parse;
}

template<typename Handler>
void parse(Parse fn, std::string_view data, Handler& handler, std::exception_ptr* error = nullptr) {
    fn(data.data(), data.size(), &handler,
       [](void* p, const char* text, std::size_t n, bool transient) {
           static_cast<Handler*>(p)->cell({text, n}, transient);
       },
       [](void* p) { static_cast<Handler*>(p)->end_row(); }, error);
}
}
'''


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def adapt(root):
    files = {key: (root/key).read_text() for key in (header, fetch, stream, dialog, library, tarball)}
    for key in (fetch, stream, header):
        files[key] = once(files[key], '#include <orcus/csv_parser.hpp>',
                          '#include <csv251.hxx>' if key != header else '#include <exception>')
    for key in (stream, header):
        files[key] = once(files[key], '    orcus::csv::parser_config maConfig;',
                          '    sc::csv251::Parse const maParse;' if key == stream else '')
    for key, pad in ((fetch, '    '), (stream, '        ')):
        config = pad+"maConfig.delimiters.push_back(',');\n"+pad+"""maConfig.text_qualifier = '"';\n"""
        files[key] = once(files[key], config, '')
    # Resolve before allocating a clip document or starting either worker.
    files[fetch] = once(files[fetch], '    mpDoc.reset(new ScDocument(SCDOCMODE_CLIP));',
                        '    sc::csv251::acquire();\n    mpDoc.reset(new ScDocument(SCDOCMODE_CLIP));')
    files[fetch] = once(files[fetch], '''    orcus::csv_parser<CSVHandler> parser(aBuffer, aHdl, maConfig);

    try
    {
        parser.parse();
    }
    catch(const orcus::parse_error&)
    {
        mbIsParseError = true;
        mpLastException = std::current_exception();''', '''    sc::csv251::parse(sc::csv251::acquire(), aBuffer, aHdl, &mpLastException);
    if (mpLastException)
    {
        mbIsParseError = true;''')
    files[stream] = once(files[stream], '        mbTerminate(false)',
                         '        mbTerminate(false),\n        maParse(sc::csv251::acquire())')
    files[stream] = once(files[stream], '''                orcus::csv_parser<CSVHandler> parser(rLine.maLine, aHdl, maConfig);
                parser.parse();''', '                sc::csv251::parse(maParse, rLine.maLine, aHdl);')
    # Keep the original exception without importing Orcus RTTI in the dialog.
    files[header] = once(files[header], 'class CSVFetchThread :', '''struct CsvParseError251 {
    std::exception_ptr cause;
};

class CSVFetchThread :''')
    files[fetch] = once(files[fetch], 'std::rethrow_exception(mxCSVFetchThread->GetLastException());',
                        'throw CsvParseError251{mxCSVFetchThread->GetLastException()};')
    files[dialog] = once(files[dialog], 'catch(const orcus::parse_error&)',
                         'catch(const sc::CsvParseError251&)')
    files[library] = once(files[library], '''ifneq ($(SYSTEM_LIBORCUS),)
$(eval $(call gb_Library_use_externals,sc,orcus))
else
$(eval $(call gb_Library_use_externals,sc,orcus-parser))
endif''', '''ifneq ($(SYSTEM_LIBORCUS),)
$(error Solaris CSV demand loading requires the bundled Orcus provider)
endif''')
    marker = 'external/liborcus/rpath.patch.0'
    files[tarball] = once(files[tarball], marker,
                          'external/liborcus/csv251.patch.0 \\\n\t'+marker)
    lines = provider.splitlines()
    files['external/liborcus/csv251.patch.0'] = (
        '--- src/parser/csv_parser_base.cpp\n+++ src/parser/csv_parser_base.cpp\n'
        f'@@ -8,6 +8,{len(lines)+6} @@\n #include "orcus/csv_parser_base.hpp"\n \n #include <cstring>\n'
        + ''.join('+'+line+'\n' for line in lines)
        + ' \n namespace orcus { namespace csv {\n \n')
    files['sc/source/ui/inc/csv251.hxx'] = client
    for key, text in files.items():
        (root/key).write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
