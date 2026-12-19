"""Exercise the generated text and workbook loops with host libxml2 and model stand-ins."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile

mod = runpy.run_path(str(Path(__file__).resolve().parents[1]/'xml-stream.py'))
root = Path(sys.argv[1])
parser = mod['synchronous']((root/mod['parser']).read_text())
sheets = mod['sheets']((root/mod['workbook']).read_text())
assert mod['sequential'] in sheets and 'rSharedPool' not in sheets
assert 'mxErrorHandler->fatalError' in parser and 'throw aExcept;' in parser
assert 'xmlFreeParserCtxt' in parser and 'm_rParser.popEntity();' in parser
start = parser.index('void FastSaxParserImpl::callbackCharacters(')
end = parser.index('void FastSaxParserImpl::callbackProcessingInstruction(', start)
stub = r'''
#include <libxml/parser.h>
#include <cassert>
#include <cstring>
#include <string>
#include <memory>
#include <vector>
struct OUString : std::string {
    OUString(const char* p, size_t n, int): std::string(p,n) {}
};
constexpr int RTL_TEXTENCODING_UTF8=0;
namespace uno { struct Any { explicit Any(const OUString&) {} }; }
struct Map {
    Map& get(uno::Any) { return *this; }
    void operator>>=(OUString&) {}
};
struct Entity {
    std::vector<char> pendingCharacters;
    std::vector<std::string> nodes;
    void characters(const OUString& text) {
        assert(pendingCharacters.empty() && pendingCharacters.capacity() <= 32768);
        nodes.push_back(text);
    }
};
struct FastSaxParserImpl {
    Map* mxMap=nullptr;
    Entity entity;
    Entity& getEntity() { return entity; }
    void callbackCharacters(const xmlChar*, int);
    void sendPendingCharacters();
};
'''
test = r'''
static int live, peak;
namespace oox::core {
struct FastParser {
    FastParser() { peak = std::max(peak, ++live); }
    ~FastParser() { --live; }
};
struct XmlFilterBase { static FastParser* createParser() { return new FastParser; } };
}
struct WorkbookFragment {
    int initialized=0, count=0, fail=-1;
    WorkbookFragment& getDocImport() { return *this; }
    void initForSheets() { ++initialized; }
    void importOoxFragment(int id, oox::core::FastParser&) {
        assert(initialized == 1 && count++ == id && live == 1);
        if (id==fail) throw id;
    }
};
struct SolarMutexGuard {};
using SheetFragmentVector = std::vector<std::pair<int,int>>;
namespace {
'''
main = r'''
int main() {
    xmlSAXHandler callbacks{};
    callbacks.characters = [](void* ctx, const xmlChar* p, int n) {
        static_cast<FastSaxParserImpl*>(ctx)->callbackCharacters(p,n);
    };
    callbacks.endElement = [](void* ctx, const xmlChar*) {
        auto& p=*static_cast<FastSaxParserImpl*>(ctx);
        if (!p.entity.pendingCharacters.empty()) p.sendPendingCharacters();
    };
    std::string large(90000,'a');
    std::string xml="<r><x>"+large+"&amp;é水</x><x>tail</x></r>";
    for (size_t chunk : {1, 511, 8192, 16384}) {
        FastSaxParserImpl parser;
        auto* doc=xmlCreatePushParserCtxt(&callbacks,&parser,nullptr,0,nullptr);
        assert(doc);
        for (size_t off=0; off<xml.size(); off+=chunk)
            assert(!xmlParseChunk(doc,xml.data()+off,std::min(chunk,xml.size()-off),0));
        assert(!xmlParseChunk(doc,nullptr,0,1));
        xmlFreeParserCtxt(doc);
        assert((parser.entity.nodes == std::vector<std::string>{large+"&é水","tail"}));
    }
    SheetFragmentVector sheets;
    for (int i=0;i<512;++i) sheets.emplace_back(0,i);
    WorkbookFragment good;
    importSheetFragments(good,sheets);
    assert(good.count==512 && !live && peak==1);
    WorkbookFragment bad;
    bad.fail=17;
    try { importSheetFragments(bad,sheets); assert(false); }
    catch(int id) { assert(id==17 && !live && bad.count==18); }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    path = folder/'test.cxx'
    path.write_text(stub + parser[start:end] + test + mod['sequential'] + main)
    flags = shlex.split(subprocess.check_output(['xml2-config', '--cflags', '--libs'], text=True))
    subprocess.run(['c++', '-std=c++20', path, *flags, '-o', folder/'test'], check=True)
    subprocess.run([folder/'test'], check=True)
    print('Four XML chunk sizes, long text, 512 sheets and failure cleanup passed')
