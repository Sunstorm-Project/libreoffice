"""Exercise the installed filter fragments through the original and revised text helpers."""
from pathlib import Path
import subprocess
import runpy
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
sample = (here/'check-config-text251.py').read_text()
stub = sample.split("stub = r'''",1)[1].split("'''",1)[0]
prefix,parser = stub.split('struct ValueParser {')
prefix += '\n#include "registry-text251.hxx"\n'
parser = 'struct ValueParser {'+parser

driver = r"""
#include <algorithm>
#include <thread>
#include <vector>
using configmgr::RecordText251;
using configmgr::RegistryText251;

int main() {
    RecordText251 pool;
    unsigned fragments = 0, requests = 0;
    size_t peakChars=0;
    int oldCalls = 0, newCalls = 0;
    for (std::string line; std::getline(std::cin,line);) {
        assert(line=="-");
        ++fragments;
        initial::ValueParser a;
        revised::ValueParser b;
        b.text251 = pool.take();
        while (std::getline(std::cin,line) && line!="+") {
            assert(!line.empty() && (line[0]=='N'||line[0]=='V') && line.size()%2==1);
            std::string bytes;
            for (size_t i=1;i<line.size();i+=2)
                bytes += char(std::stoi(line.substr(i,2),nullptr,16));
            ++requests;
            calls=0;
            a.test(bytes,line[0]=='N');
            oldCalls+=calls;
            calls=0;
            b.test(bytes,line[0]=='N');
            newCalls+=calls;
        }
        assert(line=="+");
        size_t chars=0;
        if (b.text251.names)
            for (auto& text:b.text251.names->items) chars+=text.getLength();
        if (b.text251.values)
            for (auto& text:b.text251.values->items) chars+=text.getLength();
        peakChars=std::max(chars,peakChars);
        pool.put(std::move(b.text251));
    }
    assert(fragments && requests && newCalls < oldCalls);
    std::cout << fragments << " fragments, " << requests << " field samples, "
              << oldCalls << " to " << newCalls << " decoder calls, "
              << peakChars << " peak UTF-16 units in slots\n";

    for (bool name: {true,false}) {
        revised::ValueParser p;
        for (int n: {0,1,128,129,1024,1025,3073})
            p.test(std::string(n,'x'), name);
        for (auto key: {"Ay","BT","ay","bt","Ay","AY","BT",u8"é",u8"中文",u8"🙂"})
            p.test(key, name);
        std::string mutableInput="Mutable";
        p.test(mutableInput, name);
        mutableInput[0]='B';
        p.test(mutableInput, name);
        p.test("Mutable", name);
    }
    RecordText251 isolated;
    {
        revised::ValueParser p;
        p.text251=isolated.take();
        assert(!p.text251.names && !p.text251.values);
        p.test("Name",true);
        assert(p.text251.names && !p.text251.values);
        auto nested=isolated.take();
        assert(!nested.names && !nested.values);
        nested.valueSlots()[0]=decode("nested");
        isolated.put(std::move(nested));
        isolated.put(std::move(p.text251));
    }
    {
        revised::ValueParser p;
        p.text251=isolated.take();
        assert(p.text251.names && p.text251.values);
        assert(p.text251.valueSlots()[0]==decode("nested"));
        calls=0;
        p.test("Name",true);
        assert(!calls);
        try {
            p.test(std::string(1,char(0xff)),true);
            assert(false);
        } catch (std::range_error const&) {}
        // A failed parse discards its local cache.
    }
    auto fresh=isolated.take();
    assert(!fresh.names && !fresh.values);
    std::vector<std::thread> threads;
    for (int i=0;i<4;++i) {
        threads.emplace_back([&pool,i] {
            const auto tag=decode(std::to_string(i));
            for (int n=0;n<1000;++n) {
                auto owned=pool.take();
                owned.nameSlots()[0]=tag;
                std::this_thread::yield();
                assert(owned.nameSlots()[0]==tag);
                pool.put(std::move(owned));
            }
        });
    }
    for(auto& t:threads) t.join();
    std::cout << "isolation, nested loads, bad input, retry and 4000 concurrent transfers passed\n";
}
"""


def helpers(path, changed):
    source = (path/'valueparser.cxx').read_text()
    start = source.index('static OUString promote251(')
    end = source.index('namespace {',start)
    body = source[start:end]
    declaration = parser
    if changed:
        declaration = declaration.replace('OUString recentNames_[64], recentValues_[128];',
                                          'configmgr::RegistryText251 text251;')
        assert 'text251.nameSlots()' in body and 'text251.valueSlots()' in body
    return declaration+body


def exercise(old,new,registry):
    check = prefix+'\nnamespace initial {\n'+helpers(old,False)+'\n}\n'
    check += 'namespace revised {\n'+helpers(new,True)+'\n}\n'+driver
    plain = runpy.run_path(str(here/'filter-fields251.py'))['plain']
    samples = []
    for path in sorted(registry.rglob('*.xcd')):
        for record in ET.fromstring(plain(path.read_bytes())).iter():
            if not {'sst-record251', 'sst-fields251'}.intersection(record.attrib):
                continue
            samples.append('-')
            for item in list(record.iter())[1:]:
                name = item.get('{http://openoffice.org/2001/registry}name')
                if name:
                    samples.append('N'+name.encode().hex())
                if item.tag=='value' and item.text and not len(item):
                    samples.append('V'+item.text.encode().hex())
            samples.append('+')
    if samples.count('-')!=666:
        raise ValueError('unexpected filter inventory')
    with TemporaryDirectory() as tmp:
        exe = Path(tmp)/'text'
        subprocess.run(['c++','-std=c++14','-O1','-Wall','-Wextra','-Werror','-pthread',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-I'+str(here),'-x','c++','-','-o',exe],input=check,text=True,check=True)
        subprocess.run([exe],input='\n'.join(samples)+'\n',text=True,check=True)


if __name__=='__main__':
    exercise(*map(Path,sys.argv[1:]))
