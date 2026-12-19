"""Build the real bundled CSV implementation on the build host with a counting loader."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

source = Path(sys.argv[1])
code = runpy.run_path(str(Path(__file__).resolve().parents[1]/'csv-demand.py'))
test = r'''
#include <cassert>
#include <string>
#include <vector>

constexpr auto operator""_ustr(const char16_t* p, std::size_t) { return p; }
namespace css::uno { struct RuntimeException { const char16_t* text; }; }
#define SAL_LOADMODULE_NOW 1
int calls, mode;
namespace osl {
struct Module {
    bool loadRelative(void(*)(), std::string path, int flags) {
        assert(path == "liborcus-parser-0.21.so.0" && flags == 1);
        ++calls;
        return mode != 0;
    }
    auto getFunctionSymbol(std::string name) {
        assert(name == "sunstorm_csv_v1");
        return mode == 1 ? nullptr : &sunstorm_csv_v1;
    }
};
}
#include "csv251.hxx"

struct Handler {
    std::vector<std::string> fields;
    int rows = 0;
    void begin_parse() {}
    void end_parse() {}
    void begin_row() {}
    void cell(std::string_view s, bool) { fields.emplace_back(s); }
    void end_row() { ++rows; }
};

int main() {
    using namespace sc::csv251;
    assert(!calls);
    for (mode = 0; mode < 2; ++mode) {
        try { acquire(); assert(false); } catch (const css::uno::RuntimeException&) {}
    }
    auto fn = acquire();
    Handler h;
    std::exception_ptr err;
    parse(fn, "a,\"b,c\",\"d\"\"e\"\n1,,2\n", h, &err);
    assert(!err && h.rows == 2);
    assert((h.fields == std::vector<std::string>{"a","b,c","d\"e","1","","2"}));
    // Compare Orcus's permissive handling of an unfinished quoted cell directly.
    Handler direct, bridged;
    orcus::csv::parser_config config;
    config.delimiters.push_back(',');
    config.text_qualifier = '"';
    orcus::csv_parser<Handler> reference("\"unfinished", direct, config);
    reference.parse();
    parse(fn, "\"unfinished", bridged, &err);
    assert(!err && direct.fields == bridged.fields && direct.rows == bridged.rows);
    parse(fn, "\"quoted\"x", h, &err);
    assert(err);
    try { std::rethrow_exception(err); assert(false); } catch (const orcus::parse_error&) {}
    try { parse(fn, "\"quoted\"x", h); assert(false); } catch (const orcus::parse_error&) {}
    Handler stream;
    for (int i = 0; i < 64; ++i) parse(acquire(), "1,2,3", stream);
    assert(stream.rows == 64 && stream.fields.size() == 192 && calls == 3);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ('com/sun/star/uno/RuntimeException.hpp', 'osl/module.hxx'):
        (root/name).parent.mkdir(parents=True)
        (root/name).touch()
    (root/'csv251.hxx').write_text(code['client'])
    (root/'test.cpp').write_text(code['provider']+test)
    units = ['parser_base', 'parser_global', 'exception', 'cell_buffer', 'csv_parser_base', 'utf8']
    subprocess.run(['c++', '-std=c++20', '-I', root, '-I', source/'include',
                    '-I', source/'src/include', '-I', source.parent/'mdds/include', root/'test.cpp',
                    *[source/'src/parser'/(u+'.cpp') for u in units],
                    '-o', root/'test'], check=True)
    subprocess.run([root/'test'], check=True)
    print('Bundled Orcus parsing, failure handling and repeated stream checks passed')
