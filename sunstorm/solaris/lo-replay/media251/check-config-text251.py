"""Check the generated cache helper in isolation using staged XML samples."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

helper = runpy.run_path(str(Path(__file__).with_name('config-text251.py')))['helper']
stub = r'''
#include <cassert>
#include <codecvt>
#include <iostream>
#include <locale>
#include <string>
#include <stdexcept>
using sal_Int32 = int;
int calls;
struct OUString {
    std::u16string s;
    int getLength() const { return int(s.size()); }
    bool isEmpty() const { return s.empty(); }
    const char16_t* getStr() const { return s.data(); }
    bool operator==(const OUString& x) const { return s == x.s; }
    unsigned hashCode() const {
        unsigned h = s.size();
        for (auto c: s) h = h*37u+c;
        return h;
    }
};
OUString decode(const std::string& bytes) {
    std::wstring_convert<std::codecvt_utf8_utf16<char16_t>, char16_t> cv;
    auto s = cv.from_bytes(bytes);
    if (cv.converted() != bytes.size()) throw std::range_error("partial UTF-8");
    return {s};
}
namespace xmlreader {
struct Span {
    const char *begin;
    int length;
    OUString convertFromUtf8() const {
        ++calls;
        return decode(std::string(begin, length));
    }
};
}
struct ValueParser {
    OUString recentNames_[64], recentValues_[128];
    OUString shareName(xmlreader::Span const&);
    OUString shareValue(xmlreader::Span const&);
    void test(const std::string& s, bool name) {
        xmlreader::Span span{s.data(), int(s.size())};
        auto result = name ? shareName(span) : shareValue(span);
        assert(result == decode(s));
    }
};
'''
main = r'''
int main() {
    ValueParser p;
    for (bool name: {false,true}) {
        int limit = name ? 128 : 1024;
        for (int n: {0,1,limit-1,limit,limit+1,3*limit+1}) {
            std::string key(n,'x');
            p.test(key,name);
            calls=0;
            p.test(key,name);
            assert(calls == (n == 0 || n > limit));
        }
        // Same length and hash, different bytes.
        assert(decode("Ay").hashCode() == decode("BT").hashCode());
        for (auto key: {"Ay","BT",u8"é",u8"中文",u8"🙂"}) {
            calls=0;
            p.test(key,name);
            assert(calls == 1);
        }
        // Same bucket in both caches. Refresh Ay before adding a fifth
        // string, so BT is evicted even though Ay was inserted first.
        p=ValueParser{};
        for (auto key: {"Ay","BT","ay","bt"}) p.test(key,name);
        calls=0;
        p.test("Ay",name);
        assert(calls == 0);
        p.test("AY",name);
        p.test("Ay",name);
        assert(calls == 1);
        p.test("BT",name);
        assert(calls == 2);
        p.test(std::string("a\0b",3),name);
        for (auto key: {"\xc3","\xff","\x80"}) {
            calls=0;
            try { p.test(key,name); assert(false); }
            catch (const std::range_error&) { assert(calls == 1); }
        }
    }
    int total[2]{}, hits[2]{};
    std::string line;
    while (std::getline(std::cin,line)) {
        if (line == "-") { p=ValueParser{}; continue; }
        int name = line.at(0)=='N';
        std::string bytes;
        for (size_t i=1;i<line.size();i+=2)
            bytes += char(std::stoi(line.substr(i,2),nullptr,16));
        calls=0;
        p.test(bytes,name);
        ++total[name];
        hits[name]+=calls==0;
    }
    for (int i: {1,0}) {
        assert(hits[i] && hits[i] < total[i]);
        std::cout << (i?"names ":"values ") << hits[i] << " / " << total[i] << '\n';
    }
}
'''


def components(files):
    for path in files:
        root = ET.parse(path).getroot()
        if root.tag == '{http://openoffice.org/2001/registry}data':
            yield from root
        else:
            yield root


samples = []
for node in components(sys.argv[1:]):
    samples.append('-')
    for item in node.iter():
        name = item.get('{http://openoffice.org/2001/registry}name')
        if name:
            samples.append('N' + name.encode().hex())
        if item.tag == 'value' and item.text and not len(item):
            samples.append('V' + item.text.encode().hex())
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'cache'
    subprocess.run(['c++','-std=c++14','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe],
                   input=stub+helper+main, text=True, check=True)
    subprocess.run([exe], input='\n'.join(samples)+'\n', text=True, check=True)
