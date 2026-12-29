# SPDX-License-Identifier: MPL-2.0
"""Exercise the private field reader and literal lookup against staged registry tokens."""
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
common = runpy.run_path(str(here/'check-registry-common251.py'))
reader = runpy.run_path(str(here/'config-reader251.py'))
oor = '{http://openoffice.org/2001/registry}'


def samples(registry):
    plain = runpy.run_path(str(here/'filter-fields251.py'))['plain']
    for f in sorted(registry.glob('*.xcd')):
        for component in ET.fromstring(plain(f.read_bytes())):
            if component.get(oor+'package')!='org.openoffice.TypeDetection' or component.get(oor+'name')!='Types':
                continue
            for node in component.findall('node/node'):
                if 'sst-fields251' not in node.attrib:
                    continue
                tokens = []
                for prop in node.findall('prop'):
                    if prop.get(oor+'name') not in ('URLPattern','Extensions'):
                        continue
                    value = prop.find('value')
                    if value is not None and value.text:
                        tokens.extend(value.text.split(value.get(oor+'separator',' ')))
                yield '\t'.join(tokens)


def check(src,registry,root):
    for file in ['valueparser.hxx','valueparser.cxx','xcuparser.cxx','registry-words251.hxx','registry-text251.hxx']:
        shutil.copyfile(src/file,root/file)
    reader['apply'](root)
    common['api']['apply'](root,registry/'main.xcd')
    h = (root/'valueparser.hxx').read_text()
    s = (root/'valueparser.cxx').read_text()
    stub = (here/'check-config-text251.py').read_text().split("stub = r'''")[1].split('struct ValueParser {')[0]
    stub = stub.replace('struct OUString {','''struct OUString {
    OUString()=default;
    OUString(std::u16string str):s(std::move(str)){}
    OUString(rtl_uString* v):s(v->buffer,v->length){}''')
    storage = (root/'registry-text251.hxx').read_text().split('namespace configmgr {')[1]
    storage = storage.replace('std::lock_guard<std::mutex> hold(guard);','std::lock_guard<std::mutex> hold(guard); ++locks;')
    code = common['support']+stub+'''
#include <memory>
#include <mutex>
namespace css::uno { struct Any {}; template<class T> struct Sequence {}; }
namespace configmgr {
unsigned locks;
enum Type { STRING };
'''+storage+'\nnamespace configmgr {\n'
    code += h[h.index('class ValueReader251 {'):h.index('class ValueParser :')]
    code += s[s.index('namespace registry251 {'):s.index('// Match the XML parser')]
    code += s[s.index('static OUString promote251('):s.index('namespace {',s.index('OUString ValueReader251::shareValue'))]
    code += r'''
}
int main() {
    using namespace configmgr;
    RecordText251 pool;
    std::string line;
    unsigned rows=0;
    while (std::getline(std::cin,line)) {
        ValueReader251 f(&pool);
        auto before=locks;
        for (size_t start=0; start<line.size();) {
            auto end=line.find('\t',start);
            auto token=line.substr(start,end-start);
            assert(f.shareValue({token.data(),int(token.size())})==decode(token));
            if(end==std::string::npos) break;
            start=end+1;
        }
        f.finish251(pool);
        assert(locks==before || locks==before+2);
        ++rows;
    }
    assert(rows==185);
    std::cout << rows << " packaged URL token rows, pool locks " << rows*2 << " -> " << locks << "\n";
    assert(locks==26);
    locks=0;
    for(int i=0;i<2;++i) {
        ValueReader251 a(&pool), b(&pool);
        for(std::string token: {"my.custom.extension", "é", "my.custom.extension"}) {
            xmlreader::Span span{token.data(),int(token.size())};
            assert(a.shareValue(span)==decode(token));
            assert(b.shareName(span)==decode(token));
        }
        b.finish251(pool);
        a.finish251(pool);
    }
    assert(locks==8);
    ValueReader251 failing(&pool);
    try { failing.shareValue({"\xff",1}); assert(false); }
    catch (std::range_error const&) {}
    ValueReader251 local;
    assert(local.shareValue({"custom",6})==decode("custom"));
    assert(locks==8);
    ValueReader251 flags(&pool);
    auto& slots=flags.storage251();
    assert(&flags.storage251()==&slots && locks==9);
    flags.finish251(pool);
    assert(locks==10);
}
'''
    exe = root/'probe'
    subprocess.run(['c++','-std=c++20','-O1','-I',root,'-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],input=''.join(x+'\n' for x in samples(registry)),text=True,check=True)


with tempfile.TemporaryDirectory() as tmp:
    check(Path(sys.argv[1]),Path(sys.argv[2]),Path(tmp))
